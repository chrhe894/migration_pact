"""Durations: a value and a unit."""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class Unit(str, Enum):
    HOURS = "hours"
    DAYS = "days"
    WORKING_DAYS = "working_days"
    WEEKS = "weeks"
    MONTHS = "months"
    YEARS = "years"


_ALIASES = {
    "h": Unit.HOURS, "hour": Unit.HOURS, "hours": Unit.HOURS,
    "d": Unit.DAYS, "day": Unit.DAYS, "days": Unit.DAYS,
    "wd": Unit.WORKING_DAYS, "working_day": Unit.WORKING_DAYS, "working_days": Unit.WORKING_DAYS,
    "w": Unit.WEEKS, "week": Unit.WEEKS, "weeks": Unit.WEEKS,
    "m": Unit.MONTHS, "month": Unit.MONTHS, "months": Unit.MONTHS,
    "y": Unit.YEARS, "year": Unit.YEARS, "years": Unit.YEARS,
}
_SINGULAR = {Unit.HOURS: "hour", Unit.DAYS: "day", Unit.WORKING_DAYS: "working day",
             Unit.WEEKS: "week", Unit.MONTHS: "month", Unit.YEARS: "year"}


def parse_unit(text: str) -> Unit:
    key = text.strip().lower().replace(" ", "_")
    if key in _ALIASES:
        return _ALIASES[key]
    raise ValueError(f"unknown unit: {text!r}. Use one of: {', '.join(u.value for u in Unit)}")


@dataclass(frozen=True)
class Duration:
    value: int
    unit: Unit

    def __post_init__(self):
        if not isinstance(self.value, int) or self.value < 0:
            raise ValueError(f"the length must be an integer >= 0: {self.value!r}")

    @classmethod
    def of(cls, spec) -> "Duration":
        """From [value, unit], "3 days", "72h" or a Duration."""
        if isinstance(spec, Duration):
            return spec
        if isinstance(spec, (list, tuple)) and len(spec) == 2:
            return cls(int(spec[0]), parse_unit(str(spec[1])))
        if isinstance(spec, str):
            m = re.fullmatch(r"\s*(\d+)\s*([^\d\s].*?)\s*", spec)
            if not m:
                raise ValueError(f"cannot parse duration: {spec!r}")
            return cls(int(m.group(1)), parse_unit(m.group(2)))
        raise ValueError(f"cannot parse duration: {spec!r}")

    def __str__(self) -> str:
        unit = _SINGULAR[self.unit] if self.value == 1 else self.unit.value.replace("_", " ")
        return f"{self.value} {unit}"

    def to_pair(self) -> list:
        return [self.value, self.unit.value]

    def _norm(self) -> tuple[str, int]:
        if self.unit is Unit.YEARS:
            return ("months", self.value * 12)
        if self.unit is Unit.MONTHS:
            return ("months", self.value)
        if self.unit is Unit.WEEKS:
            return ("days", self.value * 7)
        if self.unit is Unit.DAYS:
            return ("days", self.value)
        if self.unit is Unit.HOURS:
            return ("hours", self.value)
        return ("working_days", self.value)

    def comparable(self, other: "Duration") -> bool:
        return self._norm()[0] == other._norm()[0]

    def __le__(self, other: "Duration") -> bool:
        a, b = self._norm(), other._norm()
        if a[0] != b[0]:
            raise TypeError(f"cannot compare {self} with {other}")
        return a[1] <= b[1]

    def __lt__(self, other: "Duration") -> bool:
        return self <= other and self._norm() != other._norm()

    def _unit_of(self, norm: str) -> Unit:
        return {"months": Unit.MONTHS, "days": Unit.DAYS, "hours": Unit.HOURS,
                "working_days": Unit.WORKING_DAYS}[norm]

    def plus(self, other: "Duration") -> "Duration":
        if self.unit is other.unit:
            return Duration(self.value + other.value, self.unit)
        a, b = self._norm(), other._norm()
        if a[0] != b[0]:
            raise TypeError(f"cannot add {self} and {other}")
        return Duration(a[1] + b[1], self._unit_of(a[0]))

    def minus(self, other: "Duration") -> "Duration":
        if self.unit is other.unit:
            return Duration(max(self.value - other.value, 0), self.unit)
        a, b = self._norm(), other._norm()
        if a[0] != b[0]:
            raise TypeError(f"cannot subtract {other} from {self}")
        return Duration(max(a[1] - b[1], 0), self._unit_of(a[0]))
