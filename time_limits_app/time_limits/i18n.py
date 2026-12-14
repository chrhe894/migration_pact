"""Labels and messages per language.

Messages are stored as a code and parameters (for example in the audit log), and rendered
in a language when needed. Parameters are formatted per type: datetimes as
"YYYY-MM-DD HH:MM", durations with localized units, sets as "A+B", and enums and
categories by their labels.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time
from enum import Enum

from .duration import Duration


@dataclass(frozen=True)
class Msg:
    """A message that is rendered later: a code in labels/*.yaml and its parameters."""
    code: str
    params: dict = field(default_factory=dict)


class Joined(tuple):
    """Several messages rendered as sentences after each other."""


def jsonable(value):
    """Parameters and messages as JSON (for the API and the database)."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Duration):
        return value.to_pair()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Msg):
        return {"msg": value.code, "params": jsonable(value.params)}
    if isinstance(value, Joined):
        return {"joined": [jsonable(v) for v in value]}
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (set, frozenset)):
        return sorted(jsonable(v) for v in value)
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return str(value)


class Labels:
    def __init__(self, language: str, data: dict, categories: dict | None = None,
                 extra: dict | None = None):
        self.language = language
        self.data = data or {}
        self.categories = categories or {}
        self.extra = extra or {}

    # ------------------------------------------------------------------
    def text(self, value, fallback: str = "") -> str:
        """A multilingual value: a string or {language: string}."""
        if value is None:
            return fallback
        if isinstance(value, dict):
            return value.get(self.language) or next(iter(value.values()), fallback)
        return str(value)

    def duration(self, d: Duration | None) -> str:
        if d is None:
            return "—"
        forms = (self.data.get("units") or {}).get(d.unit.value)
        if not forms:
            return str(d)
        return f"{d.value} {forms[0] if d.value == 1 else forms[1]}"

    def weekday(self, d: date) -> str:
        names = self.data.get("weekdays") or ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        return names[d.weekday()]

    def enum(self, group: str, value) -> str:
        key = value.value if isinstance(value, Enum) else str(value)
        return (self.data.get(group) or {}).get(key, key)

    def category(self, code: str) -> str:
        cat = self.categories.get(code)
        return self.text(cat.label, code) if cat else code

    def fmt(self, value, key: str = "") -> str:
        if value is None:
            return "—"
        if isinstance(value, Msg):
            return self.msg(value.code, **value.params)
        if isinstance(value, Joined):
            return ". ".join(t for t in (self.fmt(v) for v in value) if t)
        if isinstance(value, datetime):
            if value.time() == time(23, 59, 59):
                return f"{value:%Y-%m-%d}"
            return f"{value:%Y-%m-%d %H:%M}"
        if isinstance(value, date):
            return value.isoformat()
        if isinstance(value, Duration):
            return self.duration(value)
        if isinstance(value, (set, frozenset, list, tuple)):
            return "+".join(sorted(str(v) for v in value))
        if isinstance(value, Enum):
            group = {"Status": "status", "Level": "level", "Flag": "flag", "Kind": "kind",
                     "ActionType": "action_type", "Mode": "mode", "Trigger": "trigger"}.get(type(value).__name__)
            return self.enum(group, value) if group else value.value
        if key == "category":
            return self.category(str(value))
        if isinstance(value, dict):
            return self.text(value)
        return str(value)

    def msg(self, _code: str, **params) -> str:
        template = (self.data.get("messages") or {}).get(_code)
        if template is None:
            return _code + (" " + str(params) if params else "")
        return template.format(**{k: self.fmt(v, k) for k, v in params.items()})
