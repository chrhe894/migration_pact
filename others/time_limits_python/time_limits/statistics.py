"""Statistics: events derived from the cases, the current state, and key figures.

Another system (for example for follow-up and EU reporting) asks the service for

    current    the time limits right now, counted per dimension (from the snapshots of the cases)
    deadlines  the time limits right now, one row each (direct data), pseudonymised
    events     the history: one row per change in a case (stat_events), in id order, with a cursor
    kpis       key figures for a period, computed from the events
    daily      counts per day, written once a day by daily_rollup

How events are made. When a command has been applied, the service compares the new snapshot of the
case with the previous one, in the same transaction:

- a time limit that is new gives "created", and "started" if it has a start
- new lines in the log give the status events met, met_late, expired, overdue,
  consequence_pending, cancelled and stopped, in the order they happened, and warning,
  action_applied, action_rejected, retracted, restarted, reverted, counter_cap_reached,
  backdated_event and backdated_attribute
- statuses without a log line (superseded, frozen, shadowed, procedure_changed, and met after a
  retracted outcome) come from comparing the status before and after

A time limit that passes and is met within one command (because the clock jumped) gets both
overdue and met_late. Events are never changed. A correction (for example a
retracted outcome) is a new event, so a report can be reproduced "as of" an earlier time.

Every event has two times: occurred_at (when it happened in the case) and registered_at (when the
service learned of it). Case ids are replaced by a pseudonym (HMAC-SHA256 with a secret salt).

Definitions of the key figures (version DEFINITIONS):

    decided          time limits whose final event in the period is met, met_late, expired or overdue
    met              final event met (also a retracted outcome, which is followed by met)
    met_in_time_rate met / decided
    lead_days        days from start to met or met_late (median and 90th percentile)
    The final event of a time limit is its last event among met, met_late, expired, overdue,
    cancelled, stopped, superseded and procedure_changed. Superseded, cancelled, stopped and
    procedure_changed time limits are counted, but not in decided.
"""
from __future__ import annotations

import hashlib
import hmac
from datetime import datetime

DEFINITIONS = "stats-1"

STATUS_EVENT = {"MET": "met", "MET_LATE": "met_late", "EXPIRED": "expired", "OVERDUE": "overdue",
                "CONSEQUENCE_PENDING": "consequence_pending", "SUPERSEDED": "superseded", "FROZEN": "frozen",
                "SHADOWED": "shadowed", "PROCEDURE_CHANGED": "procedure_changed", "CANCELLED": "cancelled",
                "STOPPED": "stopped"}
LOG_EVENT = {"deadline.warning": "warning", "attribute.applied": "action_applied",
             "attribute.rejected": "action_rejected", "attribute.no_action": "action_rejected",
             "attribute.no_effect": "action_rejected", "deadline.retracted": "retracted",
             "deadline.restarted": "restarted", "deadline.reverted": "reverted",
             "counter.cap_reached": "counter_cap_reached", "event.recorded_backdated": "backdated_event",
             "attribute.backdated": "backdated_attribute"}
TERMINAL = ("met", "met_late", "expired", "overdue", "cancelled", "stopped", "superseded", "procedure_changed")
DECIDED = ("met", "met_late", "expired", "overdue")
PASSED = ("EXPIRED", "OVERDUE", "CONSEQUENCE_PENDING")
COUNTED = ("created", "started", "warning", "action_applied", "action_rejected", "retracted", "backdated_event",
           "backdated_attribute", "counter_cap_reached")


def pseudonym(case_id: str, salt: str, enabled: bool = True) -> str:
    if not enabled:
        return case_id
    return "C-" + hmac.new(salt.encode(), case_id.encode(), hashlib.sha256).hexdigest()[:16]


def deadline_ref(deadline_id: str | None, case_ref: str) -> str | None:
    if not deadline_id:
        return None
    return case_ref + "/" + deadline_id.split("/", 1)[1] if "/" in deadline_id else f"{case_ref}/{deadline_id}"


def _t(text):
    return datetime.fromisoformat(text) if text else None


def _days(later, earlier) -> float | None:
    a, b = _t(later), _t(earlier)
    return None if a is None or b is None else round((a - b).total_seconds() / 86400, 4)


# ---------------------------------------------------------------------- deriving events
def derive(prev: dict | None, new: dict, *, case_ref: str, seq: int, client: str, registered_at: str,
           config_version: str, keeps_open=()) -> tuple[list[dict], bool]:
    """Statistics events for one command: the difference between two snapshots of a case.

    Status events come from the new lines in the log, so that every step counts, also when a time
    limit passes and is met within one command. Statuses without a log line (superseded by a new
    time limit, frozen, shadowed, procedure changed, met through a retracted outcome) come from
    comparing the statuses before and after.

    Returns the events and whether the previous log is a prefix of the new one. If it is not
    (for example after a change of configuration), the events may be incomplete, and the
    statistics should be rebuilt.
    """
    prev = prev or {"deadlines": [], "log": []}
    prev_log, new_log = prev.get("log") or [], new.get("log") or []
    consistent = len(new_log) >= len(prev_log)
    if consistent and prev_log:
        a, b = prev_log[-1], new_log[len(prev_log) - 1]
        consistent = (a["code"], a["at"], a.get("deadline")) == (b["code"], b["at"], b.get("deadline"))
    added = new_log[len(prev_log):] if consistent else []
    old = {d["id"]: d for d in prev.get("deadlines") or []}
    by_id = {d["id"]: d for d in new.get("deadlines") or []}
    now = new.get("now")
    keeps_open = set(keeps_open)
    rows: list[dict] = []
    covered: dict[str, set] = {}       # deadline id -> statuses that a log line has given an event for

    def emit(event, occurred, d=None, data=None, ref_id=None, kind=None):
        rows.append({
            "case_ref": case_ref, "deadline_ref": deadline_ref(d["id"] if d else ref_id, case_ref),
            "event": event, "occurred_at": occurred, "registered_at": registered_at, "client": client, "seq": seq,
            "template": d["template"] if d else None, "template_version": d.get("template_version") if d else None,
            "kind": d["kind"] if d else kind, "category": d["consequence"]["category"] if d else None,
            "refs": dict(d.get("references") or {}) if d else {}, "data": data or {}, "config_version": config_version})

    def base(d):
        return {"start": d["start"], "end": d["end"], "duration": d["duration"]}

    # 1. New time limits
    for d in new.get("deadlines") or []:
        if d["id"] in old:
            continue
        hist = d.get("history") or []
        created = next((e["at"] for e in added if e.get("deadline") == d["id"] and e["code"] == "deadline.created"),
                       None)
        emit("created", created or (hist[0]["at"] if hist else now), d,
             {"duration": d["duration"], "rule": d["rule"], "awaiting": d["awaiting"]})
    for d in new.get("deadlines") or []:
        p = old.get(d["id"])
        if (p is None or p["status"] == "PENDING") and d["status"] != "PENDING" and d["start"]:
            emit("started", d["start"], d, base(d))

    # 2. The log, in order
    for e in added:
        code, params = e["code"], e.get("params") or {}
        d = by_id.get(e.get("deadline"))
        status_event = None
        if d is not None:
            if code == "deadline.met":
                late = bool(d["end"] and e["at"] > d["end"])
                status_event = ("met_late" if late else "met", "MET_LATE" if late else "MET")
            elif code in ("deadline.passed", "deadline.consequence_now"):
                over = code == "deadline.passed" and params.get("category") in keeps_open
                status_event = ("overdue", "OVERDUE") if over else ("expired", "EXPIRED")
            elif code == "deadline.consequence_pending":
                status_event = ("consequence_pending", "CONSEQUENCE_PENDING")
            elif code == "deadline.cancelled":
                status_event = ("cancelled", "CANCELLED")
            elif code == "deadline.stopped":
                st = str(params.get("status") or "STOPPED")
                status_event = (STATUS_EVENT.get(st, "stopped"), st)
        if status_event:
            name, st = status_event
            data = base(d)
            if name in ("met", "met_late"):
                data.update(lead_days=_days(e["at"], d["start"]), margin_days=_days(d["end"], e["at"]))
            emit(name, e["at"], d, data)
            covered.setdefault(d["id"], set()).add(st)
            continue
        event = LOG_EVENT.get(code)
        if not event:
            continue
        data = {}
        if event in ("action_applied", "action_rejected"):
            data = {"codes": params.get("codes"), "type": params.get("type"), "mode": params.get("mode"),
                    "end": d["end"] if d else None, "duration": d["duration"] if d else None}
            if event == "action_rejected":
                reason = params.get("reason")
                data["reason"] = reason.get("msg") if isinstance(reason, dict) else code
        elif event == "warning":
            data = {"end": params.get("end"), "threshold": params.get("threshold")}
        elif event == "backdated_event":
            data = {"code": params.get("code"), "delay_days": _days(params.get("registered"), e["at"])}
        elif event == "backdated_attribute":
            data = {"codes": params.get("codes"), "delay_days": _days(registered_at, params.get("at"))}
        elif event == "counter_cap_reached":
            data = {"name": params.get("name"), "cap": params.get("cap")}
        emit(event, params.get("at") if event == "backdated_attribute" else e["at"], d, data,
             ref_id=e.get("deadline"), kind=None if d else ("COUNTER" if event == "counter_cap_reached" else None))

    # 3. Status changes without a log line
    for d in new.get("deadlines") or []:
        p = old.get(d["id"])
        prev_status = p["status"] if p else "PENDING"
        st = d["status"]
        if st == prev_status or st not in STATUS_EVENT or st in covered.get(d["id"], set()):
            continue
        hist = d.get("history") or []
        new_hist = hist[len(p.get("history") or []):] if p else hist
        occurred = None
        if st in ("MET", "MET_LATE"):
            occurred = next((h["at"] for h in reversed(new_hist)
                             if h["code"] in ("history.met", "history.met_backdated")), None)
        elif st in PASSED:
            occurred = d["end"]
        occurred = occurred or (new_hist[-1]["at"] if new_hist else None) or now
        data = dict(base(d), previous=prev_status)
        if st in ("MET", "MET_LATE"):
            data.update(lead_days=_days(occurred, d["start"]), margin_days=_days(d["end"], occurred))
        emit(STATUS_EVENT[st], occurred, d, data)
    return rows, consistent


# ---------------------------------------------------------------------- current state
def level_at(d: dict, at: str) -> str | None:
    """The monitoring level of a time limit in a snapshot, at another time than the snapshot's."""
    if d["status"] in PASSED:
        return "EXPIRED"
    if d["status"] not in ("RUNNING", "SHADOWED"):
        return None
    if d["end"] and at > d["end"]:
        return "EXPIRED"
    if d.get("warn_at") and at >= d["warn_at"]:
        return "WARNING"
    return "NORMAL"


def deadline_row(d: dict, case_ref: str, at: str) -> dict:
    return {"case_ref": case_ref, "deadline_ref": deadline_ref(d["id"], case_ref), "template": d["template"],
            "template_version": d.get("template_version"), "kind": d["kind"], "status": d["status"],
            "level": level_at(d, at), "flags": list(d.get("flags") or []), "category": d["consequence"]["category"],
            "start": d["start"], "end": d["end"], "duration": d["duration"], "references": dict(d.get("references") or {})}


def dim(row: dict, key: str):
    """A dimension of a row: a column, or ref.<type> for a reference, or flags (joined)."""
    if key.startswith("ref."):
        return (row.get("refs") if "refs" in row else row.get("references") or {}).get(key[4:])
    if key == "flags":
        return ",".join(sorted(row.get("flags") or [])) or "NORMAL"
    if key == "month":
        return (row.get("occurred_at") or "")[:7] or None
    if key == "week":
        t = _t(row.get("occurred_at"))
        return f"{t.isocalendar().year}-W{t.isocalendar().week:02d}" if t else None
    return row.get(key)


def matches(row: dict, filters: dict | None) -> bool:
    import fnmatch
    for key, want in (filters or {}).items():
        got = dim(row, key)
        if key == "template" and isinstance(want, str):
            if got is None or not fnmatch.fnmatchcase(got, want):
                return False
        elif isinstance(want, list):
            if got not in want:
                return False
        elif got != want:
            return False
    return True


def count(rows: list[dict], group_by) -> list[dict]:
    groups: dict[tuple, int] = {}
    for r in rows:
        key = tuple(dim(r, g) for g in group_by)
        groups[key] = groups.get(key, 0) + 1
    return [{**dict(zip(group_by, k)), "count": n} for k, n in sorted(groups.items(), key=lambda x: [str(v) for v in x[0]])]


# ---------------------------------------------------------------------- key figures
def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    xs = sorted(values)
    k = max(0, min(len(xs) - 1, int(-(-p * len(xs) // 1)) - 1))     # nearest rank
    return round(xs[k], 2)


def kpis(events: list[dict], since: str | None, until: str | None, group_by) -> list[dict]:
    """Key figures per group for a period, from the statistics events (see the definitions above)."""
    def inside(t):
        return t is not None and (since is None or t >= since) and (until is None or t < until)

    last: dict[str, dict] = {}       # deadline_ref -> the latest event (for the dimensions)
    final: dict[str, dict] = {}      # deadline_ref -> the final event
    for e in events:
        if not e["deadline_ref"] or e["kind"] == "COUNTER":
            continue
        last[e["deadline_ref"]] = e
        if e["event"] in TERMINAL:
            final[e["deadline_ref"]] = e
    out: dict[tuple, dict] = {}

    def bucket(e):
        key = tuple(dim(e, g) for g in group_by)
        if key not in out:
            out[key] = {**dict(zip(group_by, key)), **{f: 0 for f in TERMINAL}, **{f: 0 for f in COUNTED},
                        "extended": 0, "shortened": 0, "frozen_by_action": 0, "_lead": []}
        return out[key]

    for ref, e in final.items():
        if not inside(e["occurred_at"]):
            continue
        b = bucket({**last[ref], "occurred_at": e["occurred_at"], "client": e["client"]})
        b[e["event"]] += 1
        if e["event"] in ("met", "met_late") and e["data"].get("lead_days") is not None:
            b["_lead"].append(e["data"]["lead_days"])
    for e in events:
        if e["event"] not in COUNTED or not inside(e["occurred_at"]):
            continue
        if e["deadline_ref"] and e["deadline_ref"] in last:
            e = {**last[e["deadline_ref"]], "event": e["event"], "data": e["data"], "occurred_at": e["occurred_at"],
                 "client": e["client"]}
        b = bucket(e)
        b[e["event"]] += 1
        if e["event"] == "action_applied":
            t = (e["data"] or {}).get("type")
            if t == "EXTEND":
                b["extended"] += 1
            elif t == "SHORTEN":
                b["shortened"] += 1
            elif t == "FREEZE":
                b["frozen_by_action"] += 1
    rows = []
    for key in sorted(out, key=lambda k: [str(v) for v in k]):
        b = out[key]
        lead = b.pop("_lead")
        decided = sum(b[f] for f in DECIDED)
        b.update(decided=decided, met_in_time_rate=round(b["met"] / decided, 4) if decided else None,
                 lead_days_median=percentile(lead, 0.5), lead_days_p90=percentile(lead, 0.9))
        rows.append(b)
    return rows


def suppress(rows: list[dict], min_count: int, keys=("count", "decided")) -> list[dict]:
    """Hides small counts: a row whose count (or decided) is between 1 and min_count - 1 is suppressed."""
    if not min_count or min_count <= 1:
        return rows
    out = []
    for r in rows:
        n = next((r[k] for k in keys if isinstance(r.get(k), int)), None)
        if n is not None and 0 < n < min_count:
            out.append({**{k: v for k, v in r.items() if not isinstance(v, (int, float)) or isinstance(v, bool)
                           or k in ("template_version",)}, "suppressed": True})
        else:
            out.append(r)
    return out
