"""The service layer: commands with authorization, idempotency, locking, replay and an outbox.

    svc = Service(SqliteStore("time_limits.db"))
    svc.execute("mv-case-system", "A-1", {"type": "create", "at": "2027-03-01 09:00",
                                          "template": "F-AMMR-46", "start_code": "S-GODT"},
                idempotency_key="a1-create")
    svc.tick("2027-08-26 10:00")            # warnings and expiries that are due, in all cases
    svc.dispatch(sender)                   # deliver the outbox to subscribers

How a command is handled:

1. The client must be allowed to use the template, event or attributes, and the case (clients.yaml).
2. Within one write transaction (lock):
   a. An idempotency key that was used before returns the stored result. The same key with
      another request is a conflict.
   b. The case is rebuilt by replaying its command log with the current configuration.
   c. The command is applied. If it fails, nothing is stored.
   d. The command is appended to the log, the case row is updated (clock, next due time, state),
      and new warnings, outcomes and retractions are added to the outbox.

An HTTP API (planned: FastAPI) is a thin layer over this class.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import re
from datetime import datetime

from . import commands
from . import statistics as stats
from .config import Config, load_config
from .describe import catalog as build_catalog
from .describe import describe_template
from .engine import Engine, InvalidRequest
from .i18n import jsonable
from .templates import parse_template

SYSTEM = "system"
TEMPLATE_ID = re.compile(r"^[A-ZÅÄÖ0-9][A-ZÅÄÖ0-9_.:\-]{1,63}$")
LOADED = ("published", "superseded", "retired")     # versions that cases may refer to


class NotAllowed(PermissionError):
    pass


class Conflict(ValueError):
    """The idempotency key was used before with another request."""


class Service:
    def __init__(self, store, config: Config | None = None, clock=None, engine_factory=None,
                 language: str | None = None):
        self.store = store
        self.cfg = config or load_config()
        self.clock = clock or (lambda: datetime.now().replace(microsecond=0))
        self.engine_factory = engine_factory or (lambda cfg: Engine(cfg, language))
        self.language = language

    # ------------------------------------------------------------------ authorization
    def _client(self, client: str) -> dict:
        c = self.cfg.clients.get(client)
        if c is None:
            raise NotAllowed(f"unknown client: {client}")
        return c

    def _denied(self, client: str, what: str, code: str) -> NotAllowed:
        return NotAllowed(self.cfg.label(self.language).msg("reject.not_allowed", client=client, what=what, code=code))

    @staticmethod
    def _match(value: str, patterns) -> bool:
        return any(fnmatch.fnmatchcase(value, p) for p in patterns or [])

    def authorize_templates(self, client: str) -> None:
        if client == SYSTEM:
            return
        if not self._client(client).get("manage_templates"):
            raise self._denied(client, "templates", "manage")

    def authorize(self, client: str, case_id: str, cmd: dict | None = None) -> None:
        if client == SYSTEM:
            return
        c = self._client(client)
        if not self._match(case_id, c.get("cases")):
            raise self._denied(client, "case", case_id)
        if cmd is None:
            return
        t = cmd["type"]
        if t == "create" and not self._match(cmd["template"], [p for p in c.get("templates", []) if p != "adhoc"]):
            raise self._denied(client, "template", cmd["template"])
        if t == "adhoc" and "adhoc" not in (c.get("templates") or []):
            raise self._denied(client, "template", "adhoc")
        if t == "event" and not self._match(cmd["code"], c.get("events")):
            raise self._denied(client, "event", cmd["code"])
        if t == "attribute":
            for code in cmd["codes"]:
                if not self._match(code, c.get("attributes")):
                    raise self._denied(client, "attribute", code)

    # ------------------------------------------------------------------ commands
    def execute(self, client: str, case_id: str, command: dict, idempotency_key: str | None = None) -> dict:
        command = dict(command)
        if command.get("at") is None:
            command["at"] = self.clock()
        cmd = commands.normalize(command)
        cmd.setdefault("actor", client)
        self.authorize(client, case_id, cmd)
        if cmd["type"] == "create":
            self._pin_version(cmd)
        request_hash = hashlib.sha256(json.dumps({"case": case_id, "command": cmd}, sort_keys=True,
                                                 ensure_ascii=False).encode()).hexdigest()
        with self.store.transaction():
            if idempotency_key:
                prev = self.store.find_idempotent(client, idempotency_key)
                if prev:
                    if prev["request_hash"] != request_hash:
                        raise Conflict(f"the idempotency key {idempotency_key!r} was used for another request")
                    return {**json.loads(prev["result"]), "case": case_id, "seq": prev["seq"], "replayed": True}
            engine, row = self._rebuild(case_id)
            result = commands.apply(engine, case_id, cmd)
            now = self._now()
            seq = self.store.append_command(case_id, client, idempotency_key, request_hash, cmd, result,
                                            self.cfg.config_version, now)
            self._save(case_id, engine, row, seq, client, now)
            result = {**result, "case": case_id, "seq": seq, "clock": _dt(engine.now),
                      "config_version": row["config_version"] if row else self.cfg.config_version}
            if row and row["config_version"] != self.cfg.config_version:
                result["config_changed"] = True
        return result

    def tick(self, now=None) -> list[str]:
        """Moves the clock of every case that has something due. Returns the case ids."""
        at = commands.parse_time(now) if now is not None else self.clock()
        done = []
        for case_id in self.store.due_cases(_dt(at)):
            self.execute(SYSTEM, case_id, {"type": "advance", "at": at})
            done.append(case_id)
        return done

    # ------------------------------------------------------------------ reading
    def engine_for(self, case_id: str) -> Engine:
        """The case rebuilt from its command log."""
        engine, _ = self._rebuild(case_id)
        return engine

    def get_case(self, case_id: str, client: str = SYSTEM, language: str | None = None) -> dict:
        self.authorize(client, case_id)
        row = self.store.get_case(case_id)
        if row is None:
            raise InvalidRequest(f"unknown case: {case_id}")
        engine = self.engine_for(case_id)
        snap = engine.snapshot(language or self.language, case_id)
        snap["case"] = {"id": case_id, "config_version": row["config_version"],
                        "replayed_with": self.cfg.config_version, "next_due": _dt(engine.next_due(case_id))}
        return snap

    def find(self, client: str = SYSTEM, *, status=None, template: str | None = None,
             references: dict | None = None, case_pattern: str = "*", text: str | None = None,
             level=None, due_before=None, flags=None) -> list[dict]:
        """Time limits across cases, from the cached state.

        text: part of the name, template id, case id or description (case insensitive).
        level: NORMAL, WARNING or EXPIRED (one or several). due_before: end at or before this time.
        flags: time limits with any of these flags, for example EXTENDED.
        """
        levels = None if level is None else set([level] if isinstance(level, str) else level)
        wanted_flags = None if flags is None else set([flags] if isinstance(flags, str) else flags)
        due = _dt(commands.parse_time(due_before)) if due_before is not None else None
        needle = text.lower() if text else None
        statuses = None if status is None else set([status] if isinstance(status, str) else status)
        c = None if client == SYSTEM else self._client(client)
        out = []
        for case_id, state in self.store.states():
            if not fnmatch.fnmatchcase(case_id, case_pattern):
                continue
            if c is not None and not self._match(case_id, c.get("cases")):
                continue
            for d in state.get("deadlines", []):
                if statuses is not None and d["status"] not in statuses:
                    continue
                if template and not fnmatch.fnmatchcase(d["template"], template):
                    continue
                if references and any(d["references"].get(k) != v for k, v in references.items()):
                    continue
                if levels is not None and d.get("level") not in levels:
                    continue
                if wanted_flags is not None and not wanted_flags & set(d.get("flags") or []):
                    continue
                if due is not None and not (d.get("end") and d["end"] <= due):
                    continue
                if needle and not any(needle in str(x).lower() for x in
                                      (d["name"], d["template"], d["case"], (d.get("labels") or {}).get("description"))):
                    continue
                out.append(d)
        return out

    # ------------------------------------------------------------------ outbox
    def subscribe(self, client: str, target: str, kinds=("warning", "outcome", "retraction"),
                  case_pattern: str = "*", references: dict | None = None) -> int:
        self._client(client)
        with self.store.transaction():
            return self.store.add_subscription(client, target, list(kinds), case_pattern, references)

    def dispatch(self, sender, limit: int = 100) -> dict:
        """Delivers pending outbox messages: sender(subscription, message). At least once.

        A message is marked as sent when every matching subscription has received it. A message
        without subscribers is marked as sent at once.
        """
        subs = self.store.subscriptions()
        sent = failed = 0
        for msg in self.store.pending_outbox(limit):
            refs = msg["payload"].get("references") or {}
            targets = [s for s in subs if msg["kind"] in s["kinds"]
                       and fnmatch.fnmatchcase(msg["case_id"], s["case_pattern"])
                       and all(refs.get(k) == v for k, v in s["refs"].items())]
            try:
                for s in targets:
                    sender(s, msg)
            except Exception as exc:      # noqa: BLE001 - any delivery error is retried later
                with self.store.transaction():
                    self.store.mark_failed(msg["id"], f"{type(exc).__name__}: {exc}")
                failed += 1
                continue
            with self.store.transaction():
                self.store.mark_sent(msg["id"], self._now())
            sent += 1
        return {"sent": sent, "failed": failed}

    # ------------------------------------------------------------------ external ids
    def link_external(self, client: str, external_id: str, case_id: str) -> None:
        self.authorize(client, case_id)
        with self.store.transaction():
            self.store.link_external(client, external_id, case_id)

    def resolve_external(self, client: str, external_id: str) -> str | None:
        return self.store.resolve_external(client, external_id)

    # ------------------------------------------------------------------ templates
    def save_template(self, client: str, definition: dict) -> dict:
        """Stores a template from the user interface as a new draft version, after validation.

        The definition has the same keys as a template in a framework file. It may not use an id
        that the configuration already has.
        """
        self.authorize_templates(client)
        d = jsonable(dict(definition or {}))
        tid = d.get("id")
        if not isinstance(tid, str) or not TEMPLATE_ID.match(tid):
            raise InvalidRequest("the template id must be 2–64 characters: capital letters, digits, _ . : -")
        if tid in self.cfg.templates:
            raise InvalidRequest(f"the template id {tid} is taken by the configuration")
        d.setdefault("act", "ui")
        try:
            t = parse_template(d, "service", self.cfg.adhoc_rule)
        except (KeyError, ValueError) as exc:
            raise InvalidRequest(str(exc)) from None
        known = set(self.cfg.templates) | {r["template_id"] for r in self.store.template_versions()}
        errors, notes = self.cfg.check_template(t, known)
        if errors:
            raise InvalidRequest("; ".join(errors))
        with self.store.transaction():
            version = self.store.add_template_version(tid, d, client, self._now())
        return {"id": tid, "version": version, "status": "draft", "notes": notes}

    def publish_template(self, client: str, template_id: str, version: int | None = None) -> dict:
        """Publishes a version. New time limits use it. The previous published version is superseded."""
        self.authorize_templates(client)
        rows = self.store.template_versions(template_id)
        if not rows:
            raise InvalidRequest(f"unknown template: {template_id}")
        row = rows[-1] if version is None else next((r for r in rows if r["version"] == version), None)
        if row is None:
            raise InvalidRequest(f"template {template_id} has no version {version}")
        if row["status"] != "draft":
            raise InvalidRequest(f"template {template_id} version {row['version']} is {row['status']}, not a draft")
        with self.store.transaction():
            self.store.set_template_status(template_id, row["version"], "published", self._now())
        return {"id": template_id, "version": row["version"], "status": "published"}

    def retire_template(self, client: str, template_id: str) -> dict:
        """No new time limits from the template. Cases that use it are not affected."""
        self.authorize_templates(client)
        row = self._published(template_id)
        if row is None:
            raise InvalidRequest(f"template {template_id} has no published version")
        with self.store.transaction():
            self.store.set_template_status(template_id, row["version"], "retired")
        return {"id": template_id, "version": row["version"], "status": "retired"}

    def templates(self, client: str = SYSTEM, language: str | None = None, include_drafts: bool = False) -> list[dict]:
        """Every template the client may use, with texts: the configuration's and the stored ones."""
        lab = self.cfg.label(language or self.language)
        allowed = None if client == SYSTEM else [p for p in self._client(client).get("templates", []) if p != "adhoc"]
        out = []
        for t in self.cfg.templates.values():
            if allowed is None or self._match(t.id, allowed):
                out.append(describe_template(self.cfg, lab, t, "config", "published"))
        latest: dict[str, dict] = {}
        for r in self.store.template_versions():
            if r["status"] in ("published", "retired") or (include_drafts and r["status"] == "draft"):
                latest[r["template_id"]] = r
        for tid, r in sorted(latest.items()):
            if allowed is None or self._match(tid, allowed):
                out.append(describe_template(self.cfg, lab, self._parse_row(r), "service", r["status"]))
        return out

    def catalog(self, client: str = SYSTEM, language: str | None = None) -> dict:
        """Everything a user interface needs to show and build time limits, with texts."""
        lab = self.cfg.label(language or self.language)
        return build_catalog(self.cfg, lab, self.templates(client, language))

    def prepare(self, engine: Engine) -> Engine:
        """Adds the stored template versions that cases may refer to."""
        for r in self.store.template_versions():
            if r["status"] in LOADED:
                engine.add_template(self._parse_row(r))
        return engine

    def _parse_row(self, r: dict):
        t = parse_template(r["definition"], "service", self.cfg.adhoc_rule)
        t.version = r["version"]
        return t

    def _published(self, template_id: str) -> dict | None:
        return next((r for r in self.store.template_versions(template_id) if r["status"] == "published"), None)

    def _pin_version(self, cmd: dict) -> None:
        """A create command from a stored template records the version, so that replay gives the same result."""
        tid = cmd["template"]
        if tid in self.cfg.templates:
            return
        if cmd.get("template_version") is not None:
            ok = any(r["version"] == cmd["template_version"] and r["status"] in LOADED
                     for r in self.store.template_versions(tid))
            if not ok:
                raise InvalidRequest(f"template {tid} has no usable version {cmd['template_version']}")
            return
        row = self._published(tid)
        if row is None:
            raise InvalidRequest(f"unknown template: {tid} (no published version)")
        cmd["template_version"] = row["version"]

    # ------------------------------------------------------------------ statistics
    def authorize_statistics(self, client: str) -> None:
        if client == SYSTEM:
            return
        if not self._client(client).get("statistics"):
            raise self._denied(client, "statistics", "read")

    def _keeps_open(self) -> set[str]:
        return {c.code for c in self.cfg.categories.values() if c.keeps_open}

    def _case_ref(self, case_id: str) -> str:
        st = self.cfg.statistics
        return stats.pseudonym(case_id, self.cfg.stats_salt, bool(st.get("pseudonymize", True)))

    def _stats_meta(self, **extra) -> dict:
        st = self.cfg.statistics
        return {"definitions": stats.DEFINITIONS, "config_version": self.cfg.config_version,
                "pseudonymized": bool(st.get("pseudonymize", True)), "min_count": st.get("min_count", 0),
                "rebuild_needed": self.store.get_meta("statistics_rebuild_needed") is not None,
                "last_daily": self.store.get_meta("statistics_last_daily"), **extra}

    def _current_rows(self, at: str, filters: dict | None) -> list[dict]:
        rows = []
        for case_id, state in self.store.states():
            ref = self._case_ref(case_id)
            for d in state.get("deadlines", []):
                r = stats.deadline_row(d, ref, at)
                if stats.matches(r, filters):
                    rows.append(r)
        return rows

    def stats_deadlines(self, client: str, at=None, filters: dict | None = None) -> dict:
        """Direct data: every time limit right now, one row each, pseudonymised.

        The level is computed at the given time. The cases' clocks move with tick, so run tick
        first if the data must be current to the minute.
        """
        self.authorize_statistics(client)
        t = _dt(commands.parse_time(at)) if at else self._now()
        return {"meta": self._stats_meta(at=t), "rows": self._current_rows(t, filters)}

    def stats_current(self, client: str, group_by=("template", "status"), at=None, filters: dict | None = None) -> dict:
        """The time limits right now, counted per dimension (template, status, level, kind, category,
        flags, template_version or ref.<type>)."""
        self.authorize_statistics(client)
        t = _dt(commands.parse_time(at)) if at else self._now()
        rows = stats.count(self._current_rows(t, filters), list(group_by))
        return {"meta": self._stats_meta(at=t, group_by=list(group_by)),
                "rows": stats.suppress(rows, self.cfg.statistics.get("min_count", 0))}

    def stats_events(self, client: str, since=None, until=None, time: str = "occurred", events=None,
                     after_id: int = 0, limit: int = 1000, as_of=None) -> dict:
        """The history: statistics events in id order. Fetch more with after_id = the last id received."""
        self.authorize_statistics(client)
        if time not in ("occurred", "registered"):
            raise InvalidRequest("time must be occurred or registered")
        rows = self.store.stat_events(_opt(since), _opt(until), time, events, after_id, limit, _opt(as_of))
        return {"meta": self._stats_meta(time=time, as_of=_opt(as_of),
                                         next_after_id=rows[-1]["id"] if len(rows) == limit else None),
                "rows": rows}

    def stats_kpis(self, client: str, since=None, until=None, group_by=("template",), as_of=None,
                   filters: dict | None = None) -> dict:
        """Key figures for a period [since, until). as_of: only what the service knew at that time,
        so that an earlier report can be reproduced."""
        self.authorize_statistics(client)
        evs = [e for e in self.store.stat_events(as_of=_opt(as_of)) if stats.matches(e, filters)]
        rows = stats.kpis(evs, _opt(since), _opt(until), list(group_by))
        return {"meta": self._stats_meta(since=_opt(since), until=_opt(until), as_of=_opt(as_of),
                                         group_by=list(group_by)),
                "rows": stats.suppress(rows, self.cfg.statistics.get("min_count", 0))}

    DAILY_DIMS = ("template", "template_version", "kind", "status", "level", "category")

    def daily_rollup(self, at=None) -> dict:
        """Counts the time limits once a day. Moves the clocks first (tick), so that levels and
        expiries are current. Running it again the same day replaces the day's counts."""
        t = commands.parse_time(at) if at is not None else self.clock()
        self.tick(t)
        ts, day = _dt(t), t.date().isoformat()
        groups: dict[str, tuple[dict, int]] = {}
        for r in self._current_rows(ts, None):
            dims = {k: r[k] for k in self.DAILY_DIMS}
            dims["references"] = r["references"]
            key = json.dumps(dims, sort_keys=True, ensure_ascii=False)
            groups[key] = (dims, groups.get(key, (dims, 0))[1] + 1)
        with self.store.transaction():
            self.store.replace_daily(day, list(groups.values()), self._now())
            self.store.set_meta("statistics_last_daily", day)
        return {"day": day, "rows": len(groups), "time_limits": sum(n for _, n in groups.values())}

    def stats_daily(self, client: str, since=None, until=None, group_by=("template", "status")) -> dict:
        """The daily counts for days [since, until], summed per day and dimension."""
        self.authorize_statistics(client)
        out: dict[tuple, int] = {}
        for r in self.store.daily(_day(since), _day(until)):
            row = {**r["dims"], "refs": r["dims"].get("references") or {}}
            key = (r["day"],) + tuple(stats.dim(row, g) for g in group_by)
            out[key] = out.get(key, 0) + r["count"]
        rows = [{"day": k[0], **dict(zip(group_by, k[1:])), "count": n}
                for k, n in sorted(out.items(), key=lambda x: [str(v) for v in x[0]])]
        return {"meta": self._stats_meta(group_by=list(group_by)),
                "rows": stats.suppress(rows, self.cfg.statistics.get("min_count", 0))}

    def rebuild_statistics(self) -> dict:
        """Recreates every statistics event from the command logs, for example after a change of
        definitions or configuration. Daily counts are not recreated: they record what was known that day."""
        total = 0
        with self.store.transaction():
            self.store.clear_stat_events()
            for case_id in self.store.case_ids():
                engine = self.prepare(self.engine_factory(self.cfg))
                prev = None
                ref = self._case_ref(case_id)
                for c in self.store.commands(case_id):
                    commands.apply(engine, case_id, c["command"])
                    state = engine.snapshot(None, case_id)
                    rows, _ = stats.derive(prev, state, case_ref=ref, seq=c["seq"], client=c["client"],
                                           registered_at=c["recorded_at"], config_version=self.cfg.config_version,
                                           keeps_open=self._keeps_open())
                    self.store.add_stat_events(rows)
                    total += len(rows)
                    prev = state
            self.store.set_meta("statistics_rebuild_needed", None)
        return {"events": total}

    # ------------------------------------------------------------------ internals
    def _now(self) -> str:
        return _dt(self.clock())

    def _rebuild(self, case_id: str):
        engine = self.prepare(self.engine_factory(self.cfg))
        for c in self.store.commands(case_id):
            commands.apply(engine, case_id, c["command"])
        return engine, self.store.get_case(case_id)

    def _save(self, case_id: str, engine: Engine, row: dict | None, seq: int, client: str = SYSTEM,
              now: str | None = None) -> None:
        state = engine.snapshot(None, case_id)
        prev = json.loads(row["state"]) if row else None
        events, consistent = stats.derive(prev, state, case_ref=self._case_ref(case_id), seq=seq, client=client,
                                          registered_at=now or self._now(), config_version=self.cfg.config_version,
                                          keeps_open=self._keeps_open())
        self.store.add_stat_events(events)
        if not consistent:
            self.store.set_meta("statistics_rebuild_needed", self._now())
        self.store.save_case(case_id, config_version=row["config_version"] if row else self.cfg.config_version,
                             replayed_with=self.cfg.config_version, now=self._now(), clock=_dt(engine.now),
                             next_due=_dt(engine.next_due(case_id)), last_seq=seq, state=state)
        known = self.store.outbox_keys(case_id)
        by_id = {d["id"]: d for d in state["deadlines"]}
        for n in state["warnings"]:
            self._out(case_id, "warning", f"warning|{n['deadline']}|{n['at']}", n, by_id, known)
        for o in state["outcomes"]:
            self._out(case_id, "outcome", f"outcome|{o['deadline']}|{o['at']}", o, by_id, known)
            if o["retracted"]:
                self._out(case_id, "retraction", f"retraction|{o['deadline']}|{o['at']}", o, by_id, known)

    def _out(self, case_id, kind, key, item, by_id, known) -> None:
        if key in known:
            return
        d = by_id.get(item["deadline"]) or {}
        payload = {**item, "kind": kind, "key": key, "template": d.get("template"),
                   "references": d.get("references") or {}}
        self.store.add_outbox(case_id, kind, key, payload, self._now())


def _dt(x) -> str | None:
    return x.isoformat(sep=" ") if x else None


def _opt(x) -> str | None:
    """A period bound. A date without a time means the start of the day (not 12:00 as elsewhere)."""
    if x in (None, ""):
        return None
    text = str(x).strip()
    if len(text) == 10:
        return f"{text} 00:00:00"
    return _dt(commands.parse_time(x))


def _day(x) -> str | None:
    if x in (None, ""):
        return None
    return commands.parse_time(x).date().isoformat()
