"""Commands: the only way to change a case.

A command is JSON-ready data. The service stores every command in the command log, and the
state of a case is the result of applying its commands in order (replay). The scenario runner
uses the same function, so the engine behaves the same with and without the service.

    {"type": "create",    "at": T, "template": ID, "template_version": N?, "start": T?, "start_code": CODE?, "wait": false,
                          "warning": [5, days]?, "references": {...}?, "data": {...}?}
    {"type": "adhoc",     "at": T, "name": TEXT, "duration": [2, days] | null, "start": T?, "wait": false,
                          "rule": CODE?, "category": CODE?, "consequence": TEXT?, "start_codes": [...]?,
                          "stop": [...]?, "restart": [...]?, "on_expiry": CODE?, "on_warning": CODE?, "target": DURATION?,
                          "backward": false, "template_id": ID?, "warning": DURATION?, "source": TEXT?,
                          "jurisdiction": ID?, "references": {...}?, "actions": [...]?}
    {"type": "attribute", "at": T, "deadline": REF, "codes": [CODE, ...], "occurred": T?, "requested": DURATION?}
    {"type": "event",     "at": T, "code": CODE, "occurred": T?, "data": {...}?}
    {"type": "advance",   "at": T}

T is the time of registration ("YYYY-MM-DD HH:MM"). occurred is when it really happened, if
earlier (backdating). The clock of the case moves to T before the command and stays at T after.
REF is a time limit id or a template id. actor and source may be given on every command.
"""
from __future__ import annotations

from datetime import date, datetime, time

from .engine import Engine, InvalidRequest
from .i18n import jsonable

TYPES = {"create", "adhoc", "attribute", "event", "advance"}
ADHOC_KEYS = {"name", "duration", "start", "wait", "rule", "category", "consequence", "start_codes", "stop",
              "restart", "on_expiry", "on_warning", "target", "backward", "template_id", "warning", "source", "jurisdiction",
              "references", "actions"}


def parse_time(value) -> datetime:
    """A datetime from ISO text. A date without a time means 12:00."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, time(12, 0))
    text = str(value).strip()
    if len(text) == 10:
        return datetime.combine(date.fromisoformat(text), time(12, 0))
    return datetime.fromisoformat(text)


def normalize(cmd: dict) -> dict:
    """Checks a command and makes it JSON-ready (times as text)."""
    if not isinstance(cmd, dict) or cmd.get("type") not in TYPES:
        raise InvalidRequest(f"the command type must be one of {sorted(TYPES)}")
    out = jsonable(cmd)
    if "at" not in out or out["at"] is None:
        raise InvalidRequest("the command has no time (at)")
    for key in ("at", "occurred", "start"):
        if out.get(key) is not None:
            try:
                out[key] = parse_time(out[key]).isoformat(sep=" ")
            except ValueError:
                raise InvalidRequest(f"invalid time in {key}: {out[key]!r}") from None
    t = out["type"]
    need = {"create": ["template"], "adhoc": ["name"], "attribute": ["deadline", "codes"], "event": ["code"]}
    for key in need.get(t, []):
        if not out.get(key):
            raise InvalidRequest(f"{t}: {key} is missing")
    if t == "attribute" and isinstance(out["codes"], str):
        out["codes"] = [out["codes"]]
    if t == "adhoc":
        unknown = set(out) - ADHOC_KEYS - {"type", "at", "occurred", "actor", "source"}
        if unknown:
            raise InvalidRequest(f"adhoc: unknown keys {sorted(unknown)}")
    return out


def apply(engine: Engine, case_id: str, cmd: dict) -> dict:
    """Applies a normalized command. Returns a JSON-ready result."""
    at = parse_time(cmd["at"])
    if engine.now is None or at >= engine.now:
        engine.advance(at)
    else:
        at = engine.now        # a late command does not move the clock back
    when = parse_time(cmd["occurred"]) if cmd.get("occurred") else at
    actor, source = cmd.get("actor", ""), cmd.get("source", "")
    t = cmd["type"]
    result: dict = {"type": t}
    if t == "create":
        start = None if cmd.get("wait") else (parse_time(cmd["start"]) if cmd.get("start") else when)
        d = engine.create(cmd["template"], case_id, start_at=start, start_code=cmd.get("start_code"),
                          actor=actor, source=source, data=cmd.get("data"), warning=cmd.get("warning"),
                          references=cmd.get("references"), template_version=cmd.get("template_version"))
        result["deadline"] = d.id
    elif t == "adhoc":
        start = None if cmd.get("wait") else (parse_time(cmd["start"]) if cmd.get("start") else when)
        d = engine.create_adhoc(
            case_id, cmd["name"], cmd.get("duration"), start_at=start, rule=cmd.get("rule"),
            category=cmd.get("category") or "NONE_STATED", consequence=cmd.get("consequence") or "",
            start_codes=cmd.get("start_codes"), stop_events=cmd.get("stop"), restart_events=cmd.get("restart"),
            actions=cmd.get("actions"), target=cmd.get("target"), source=cmd.get("source", ""),
            backward=bool(cmd.get("backward")), on_expiry=cmd.get("on_expiry"), on_warning=cmd.get("on_warning"),
            template_id=cmd.get("template_id"), actor=actor, warning=cmd.get("warning"),
            jurisdiction=cmd.get("jurisdiction"), references=cmd.get("references"))
        result["deadline"] = d.id
    elif t == "attribute":
        res = engine.apply_attribute(cmd["deadline"], cmd["codes"], at=when, case_id=case_id,
                                     requested=cmd.get("requested"), actor=actor, source=source)
        result["results"] = [{"deadline": r.deadline_id, "text": r.text, "rejected": r.rejected,
                              "created": r.created, "message": jsonable(r.message)} for r in res]
    elif t == "event":
        ev = engine.record_event(cmd["code"], when, case_id, cmd.get("data") or {}, actor, source)
        result["event"] = {"code": ev.code, "at": ev.at.isoformat(sep=" ")}
    engine.advance(at)
    return result
