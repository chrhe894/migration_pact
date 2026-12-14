"""The time limit engine: creates time limits, receives events and action attributes, and works out outcomes.

Principles (see docs/design.md):

- A time limit is never paused. Freezing means that a new time limit runs from a new start.
- An action with a new start creates a new time limit (SUCCESSOR) that replaces its predecessor.
- An action with revert (for example detention under AMMR 45) creates a shortened time limit (BRANCH).
  The ordinary time limit is shadowed meanwhile and applies again when the shortened one passes.
- Other actions change the time limit in place and are logged.
- The clock only moves forward. advance() handles every time limit that passes, in time order.
  Events and attributes may be backdated. They do not move the clock.

Everything country or framework specific comes from the configuration (config.py): calendars,
calculation rules, consequence categories, templates, processes, warning thresholds and labels.
Log and history entries are stored as a message code with parameters, and rendered per language.
"""
from __future__ import annotations

import fnmatch
import json
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta

from .accumulator import Counter
from .calendar import Calendar
from .config import Config, ConfigError, load_config
from .duration import Duration, Unit
from .i18n import Joined, Labels, Msg, jsonable
from .model import (ACTIVE, OPEN, ActionSpec, ActionType, AuditEntry, Deadline, Event, Flag, HistoryEntry,
                    Kind, Level, Mode, Notice, Outcome, Status, Template)
from .rules import END_OF_DAY, CalcRule, add_months, compute_end
from .templates import parse_action

PASSED = (Status.EXPIRED, Status.OVERDUE, Status.CONSEQUENCE_PENDING)


class ActionRejected(Exception):
    def __init__(self, code: str, **params):
        super().__init__(code)
        self.msg = Msg(code, params)


class InvalidRequest(ValueError):
    """The request breaks the configuration (unknown template, invalid reference …)."""


@dataclass
class ApplyResult:
    deadline_id: str
    action: ActionSpec | None
    text: str
    message: object = None
    created: list[str] = field(default_factory=list)
    rejected: bool = False


class Engine:
    def __init__(self, config: Config | None = None, language: str | None = None):
        self.cfg = config or load_config()
        self.labels: Labels = self.cfg.label(language)
        self.templates: dict[str, Template] = dict(self.cfg.templates)
        self.calendars: dict[str, Calendar] = {}
        self.deadlines: dict[str, Deadline] = {}
        self.events: list[Event] = []
        self.outcomes: list[Outcome] = []
        self.notices: list[Notice] = []
        self.audit: list[AuditEntry] = []
        self.counters: dict[tuple[str, str], Counter] = {}
        self.processes = list(self.cfg.processes)
        self.counter_defs: dict[str, dict] = {}
        for p in self.processes:
            self.counter_defs.update(p.counters)
        self.now: datetime | None = None
        self._seq = 0
        # Warning thresholds. Order: the time limit's own, the template's, by unit, the default.
        self.warning_default: Duration | None = self.cfg.warning_default
        self.warning_by_unit: dict[Unit, Duration] = dict(self.cfg.warning_by_unit)

    # ------------------------------------------------------------------ configuration
    def calendar(self, jurisdiction: str | None = None) -> Calendar:
        jid = jurisdiction or self.cfg.default_jurisdiction
        if jid not in self.calendars:
            self.calendars[jid] = self.cfg.calendar(jid, self.labels.language)
        return self.calendars[jid]

    def rule(self, d: Deadline) -> CalcRule:
        return self.cfg.resolve_rule(d.rule, d.jurisdiction)

    def configure_warnings(self, default=None, by_unit: dict | None = None) -> None:
        """Changes the warning thresholds. by_unit: {unit: duration}, for example {"hours": "12 hours"}."""
        if default is not None:
            self.warning_default = Duration.of(default)
        for unit, dur in (by_unit or {}).items():
            u = unit if isinstance(unit, Unit) else Duration.of([1, unit]).unit
            if dur is None:
                self.warning_by_unit.pop(u, None)
            else:
                self.warning_by_unit[u] = Duration.of(dur)
        for d in self.deadlines.values():
            if d.status is Status.RUNNING:
                d.warn_at = self._warn_at(d)

    def add_template(self, t: Template) -> None:
        self.templates[t.key] = t

    def _tpl(self, d: Deadline) -> Template:
        return self.templates[d.template_key or d.template_id]

    def text(self, value) -> str:
        return self.labels.text(value)

    # ------------------------------------------------------------------ create
    def create(self, template_id: str, case_id: str, start_at: datetime | None = None,
               start_code: str | None = None, actor: str = "", source: str = "",
               data: dict | None = None, warning=None, references: dict | None = None,
               template_version: int | None = None) -> Deadline:
        """Creates a time limit from a template. The clock is not moved.

        The start may lie in the past (registered afterwards) or in the future (for example a
        planned transfer that a time limit counted backwards is based on).
        """
        key = f"{template_id}@{template_version}" if template_version is not None else template_id
        if key not in self.templates:
            raise InvalidRequest(f"unknown template: {key}")
        t = self.templates[key]
        refs = dict(t.references)
        refs.update(references or {})
        errors = self.cfg.check_references(refs, f"time limit {template_id}")
        if errors:
            raise InvalidRequest("; ".join(errors))
        d = self._instantiate(t, case_id)
        d.references = refs
        d.data = dict(data or {})
        if warning is not None:
            d.warning = Duration.of(warning)
        self._log(start_at or self.now, case_id, "deadline.created", d.id, actor, source, name=d.name)
        if start_at is not None:
            self._start(d, start_at, start_code or (t.start_codes[0] if t.start_codes else None))
        else:
            ev = self._latest_event(case_id, d.awaiting)
            if ev:
                self._start(d, ev.at, ev.code)
        return d

    def create_adhoc(self, case_id: str, name, duration, start_at: datetime | None = None, *,
                     rule: str | None = None, category: str = "NONE_STATED", consequence="",
                     start_codes=None, stop_events=None, restart_events=None, actions=None, target=None,
                     source: str = "", backward: bool = False, on_expiry: str | None = None, on_warning: str | None = None,
                     template_id: str | None = None, actor: str = "", warning=None,
                     jurisdiction: str | None = None, references: dict | None = None) -> Deadline:
        """Creates a time limit without a template ("on demand"). A template is created behind the scenes."""
        self._seq += 1
        tid = template_id or f"ADHOC-{self._seq}"
        if tid in self.cfg.templates:
            raise InvalidRequest(f"template id {tid} is taken by the configuration")
        rule = rule or self.cfg.adhoc_rule
        jid = jurisdiction or self.cfg.default_jurisdiction
        try:
            self.cfg.resolve_rule(rule, jid)
        except ConfigError as exc:
            raise InvalidRequest(str(exc)) from None
        if category not in self.cfg.categories:
            raise InvalidRequest(f"unknown consequence category: {category}")
        starts = list(start_codes or [])
        t = Template(
            id=tid, name=name, framework="adhoc", act="adhoc", source=source,
            duration=Duration.of(duration) if duration is not None else None,
            start_codes=starts, rule=rule, category=category,
            consequence=consequence or self.cfg.categories[category].label,
            actions=[a if isinstance(a, ActionSpec) else parse_action(a, starts, f"adhoc {tid}")
                     for a in (actions or [])],
            stop_events=list(stop_events or []), restart_events=list(restart_events or []),
            on_expiry=on_expiry, on_warning=on_warning, target=Duration.of(target) if target else None,
            backward=backward,
            warning=Duration.of(warning) if warning else None, jurisdiction=jid)
        self.add_template(t)
        return self.create(tid, case_id, start_at=start_at, actor=actor, source=source, references=references)

    def _instantiate(self, t: Template, case_id: str, *, name: str | None = None,
                     duration: Duration | None | str = "template", kind: Kind = Kind.ORDINARY,
                     parent: Deadline | None = None) -> Deadline:
        self._seq += 1
        did = f"{case_id}/{t.id}#{self._seq}"
        jid = t.jurisdiction or (parent.jurisdiction if parent else self.cfg.default_jurisdiction)
        rule = self.cfg.resolve_rule(t.rule, jid).code
        d = Deadline(
            id=did, case_id=case_id, template_id=t.id, name=name or self.text(t.name), source=t.source,
            duration=t.duration if duration == "template" else duration, rule=rule,
            category=t.category, consequence=t.consequence, jurisdiction=jid, kind=kind,
            awaiting=list(t.start_codes), target=t.target, on_expiry=t.on_expiry,
            stop_events=list(t.stop_events), restart_events=list(t.restart_events),
            backward=t.backward, references=dict(t.references))
        d.root_id = parent.root_id if parent else did
        d.parent_id = parent.id if parent else None
        d.template_key, d.template_version = t.key, t.version
        self.deadlines[did] = d
        return d

    # ------------------------------------------------------------------ start and computation
    def _start(self, d: Deadline, at: datetime, code: str | None) -> None:
        d.start_at, d.start_code, d.awaiting = at, code, []
        d.status = Status.RUNNING
        if self.now is not None and at < self.now:
            why = Msg("history.start_backdated", {"code": code, "registered": self.now})
        else:
            why = Msg("history.start", {"code": code})
        self._recompute(d, at, why)
        if self.now is not None and d.end_at is not None and d.end_at < self.now:
            self._log(self.now, d.case_id, "deadline.already_passed", d.id, name=d.name, end=d.end_at)
        parent = self.deadlines.get(d.parent_id) if d.parent_id else None
        if d.kind is Kind.SUCCESSOR and parent:
            if parent.status in ACTIVE | {Status.OVERDUE}:
                parent.status = Status.SUPERSEDED
                self._hist(parent, at, "history.superseded_by", id=d.id)
            parent.successor_pending = None
        if d.kind is Kind.BRANCH:
            if parent and parent.kind is Kind.BRANCH and parent.status in ACTIVE:
                parent.status = Status.SUPERSEDED
                self._hist(parent, at, "history.superseded_by", id=d.id)
            if parent:
                parent.successor_pending = None
            owner = self.deadlines[d.reverts_to]
            head = self._head(owner.root_id)
            if head.status is Status.RUNNING:
                head.status = Status.SHADOWED
                self._hist(head, at, "history.shadowed_by", id=d.id)
        for item in d.deferred:
            self.apply_attribute(d.id, item["codes"], requested=item.get("requested"),
                                 actor=item.get("actor", ""), source=item.get("source", ""))
        d.deferred = []

    def _recompute(self, d: Deadline, at: datetime | None, why: Msg, actor: str = "", source: str = "") -> None:
        before = d.end_at
        if d.start_at is None:
            return
        rule = self.rule(d)
        cal = self.calendar(d.jurisdiction)
        steps: list[str] = []
        end = None
        if d.duration is not None and not d.open_until:
            res = compute_end(d.start_at, d.duration, rule, cal, d.backward, self.labels)
            end, steps, base = res.end, list(res.steps), res.nominal
            if d.extra:
                steps.append(self.labels.msg("calc.extra_note"))
            for extra in d.extra:
                # An addition runs from the nominal end. The move to a working day is made once, last.
                res2 = compute_end(base, extra, rule, cal, False, self.labels)
                steps.append(self.labels.msg("calc.extra", duration=extra, date=base.date(),
                                             steps="; ".join(res2.steps[1:])))
                end, base = res2.end, res2.nominal
        d.end_at, d.steps = end, steps
        d.warn_at = self._warn_at(d)
        if d.warn_at is None or self.now is None or d.warn_at > self.now:
            d.warned = False
        if d.target and d.start_at:
            d.target_end = compute_end(d.start_at, d.target, rule, cal, False, self.labels).end
        d.processed = False
        self._hist(d, at, why.code, actor, source, before, end, **why.params)

    def restart(self, ref: str, at: datetime, code: str = "", case_id: str | None = None) -> Deadline:
        d = self.resolve(ref, case_id)
        self.advance(at)
        self._restart(d, at, code)
        return d

    def _restart(self, d: Deadline, at: datetime, code: str) -> None:
        if d.status is Status.PENDING:
            self._start(d, at, None)
            return
        d.start_at = at
        d.status = Status.RUNNING
        self._recompute(d, at, Msg("history.restart", {"code": code}))
        self._log(at, d.case_id, "deadline.restarted", d.id, code=code, name=d.name)

    # ------------------------------------------------------------------ lookup
    def resolve(self, ref: str, case_id: str | None = None) -> Deadline:
        """A time limit by id, or by template id (the head of the chain) within a case."""
        if ref in self.deadlines:
            return self.deadlines[ref]
        cands = [d for d in self.deadlines.values()
                 if d.template_id == ref and (case_id is None or d.case_id == case_id)]
        if not cands:
            raise InvalidRequest(f"no time limit {ref!r}" + (f" in case {case_id}" if case_id else ""))
        roots = [d for d in cands if d.kind is Kind.ORDINARY]
        root = (roots or cands)[-1]
        return self._head(root.root_id)

    def lineage(self, root_id: str) -> list[Deadline]:
        return [d for d in self.deadlines.values() if d.root_id == root_id]

    def _head(self, root_id: str) -> Deadline:
        """The time limit in the chain that actions apply to."""
        chain = [d for d in self.lineage(root_id) if d.kind in (Kind.ORDINARY, Kind.SUCCESSOR)]
        if not chain:
            return self.deadlines[root_id]
        for wanted in ((Status.RUNNING, Status.SHADOWED), (Status.PENDING,), (Status.FROZEN,)):
            hits = [d for d in chain if d.status in wanted]
            if hits:
                return hits[-1]
        return chain[-1]

    def _latest_event(self, case_id: str, codes) -> Event | None:
        codes = set(codes or [])
        hits = [ev for ev in self.events if ev.case_id == case_id and ev.code in codes]
        return max(hits, key=lambda ev: ev.at) if hits else None

    def find(self, case_id: str | None = None, status=None, template: str | None = None,
             references: dict | None = None) -> list[Deadline]:
        """Time limits by case, status (one or several), template id pattern and references."""
        statuses = None
        if status is not None:
            statuses = {Status(s) for s in ([status] if isinstance(status, (str, Status)) else status)}
        out = []
        for d in self.deadlines.values():
            if case_id is not None and d.case_id != case_id:
                continue
            if statuses is not None and d.status not in statuses:
                continue
            if template and not fnmatch.fnmatchcase(d.template_id, template):
                continue
            if references and any(d.references.get(k) != v for k, v in references.items()):
                continue
            out.append(d)
        return out

    def next_due(self, case_id: str | None = None) -> datetime | None:
        """The next time something happens without input: a warning, an expiry or a counter cap."""
        times = []
        for d in self.deadlines.values():
            if (case_id is None or d.case_id == case_id) and d.status is Status.RUNNING and d.end_at:
                times.append(d.end_at)
                if d.warn_at and not d.warned and d.warn_at <= d.end_at:
                    times.append(d.warn_at)
        for c in self.counters.values():
            if (case_id is None or c.case_id == case_id) and not c.reported:
                end = c.cap_end()
                if end:
                    times.append(end)
        return min(times) if times else None

    # ------------------------------------------------------------------ action attributes
    def apply_attribute(self, ref: str, codes, at: datetime | None = None, case_id: str | None = None,
                        requested=None, actor: str = "", source: str = "") -> list[ApplyResult]:
        """Applies one or more action attributes and carries out the action they trigger."""
        backdated = at is not None and self.now is not None and at < self.now
        if at is not None and not backdated:
            self.advance(at)
        at = at or self.now
        codes = {codes} if isinstance(codes, str) else set(codes)
        d0 = self.resolve(ref, case_id)
        if backdated:
            self._log(self.now, d0.case_id, "attribute.backdated", d0.id, actor, source, codes=codes, at=at)
        try:
            return self._apply(d0, codes, at, requested, actor, source)
        finally:
            if backdated:
                self.advance(self.now)

    def _apply(self, d0: Deadline, codes: set[str], at: datetime, requested, actor: str,
               source: str) -> list[ApplyResult]:
        head = self._head(d0.root_id)
        if head.status is Status.PENDING:
            head.attributes |= codes
            head.deferred.append({"codes": sorted(codes), "requested": jsonable(requested), "actor": actor,
                                  "source": source})
            m = Msg("attribute.deferred", {"codes": codes})
            self._log(at, head.case_id, m.code, head.id, actor, source, **m.params)
            return [ApplyResult(head.id, None, self.labels.fmt(m), m)]
        branches = [b for b in self.lineage(head.root_id) if b.kind is Kind.BRANCH and b.status in ACTIVE]
        results = []
        for m in [head] + branches:
            m.attributes |= codes
        for m in [head] + branches:
            a = self._choose(m, codes)
            if a is None:
                if m is head:
                    m.attributes -= codes
                    msg = Msg("attribute.no_action", {"codes": codes, "name": m.name})
                    self._log(at, m.case_id, msg.code, m.id, actor, source, **msg.params)
                    results.append(ApplyResult(m.id, None, self.labels.fmt(msg), msg, rejected=True))
                continue
            try:
                results.append(self._execute(m, a, codes, at, requested, actor, source))
            except ActionRejected as exc:
                m.attributes -= codes
                self._log(at, m.case_id, "attribute.rejected", m.id, actor, source, reason=exc.msg)
                results.append(ApplyResult(m.id, a, self.labels.fmt(exc.msg), exc.msg, rejected=True))
        return results

    def _choose(self, m: Deadline, new: set[str]) -> ActionSpec | None:
        t = self._tpl(m)
        cands = []
        for a in t.actions:
            if not (a.attributes & new) or not a.attributes <= m.attributes:
                continue
            if m.kind is Kind.BRANCH:
                if not m.branch_attrs < a.attributes:
                    continue
            elif a.attributes & m.owned_by_branch:
                continue
            cands.append(a)
        return max(cands, key=lambda a: len(a.attributes)) if cands else None

    def _duration_for(self, a: ActionSpec, requested) -> Duration | None:
        if requested is not None:
            req = Duration.of(requested)
            if a.duration is not None:
                if a.cap:
                    try:
                        ok = req <= a.duration
                    except TypeError:
                        raise ActionRejected("reject.cap_incomparable", requested=req, cap=a.duration) from None
                    if not ok:
                        raise ActionRejected("reject.cap_exceeded", requested=req, cap=a.duration)
                elif req != a.duration:
                    raise ActionRejected("reject.fixed", fixed=a.duration, requested=req)
            return req
        if a.mode is Mode.BY_AGREEMENT or a.input_required:
            raise ActionRejected("reject.input_required")
        return a.duration

    def _check_used(self, m: Deadline, a: ActionSpec, dur: Duration, requested) -> Duration:
        """An addition with a cap may be used up to the cap, also in several steps and on different grounds.

        Grounds with the same effect (for example high pressure, complexity and the applicant's
        failure in APR 35.5) share the same cap.
        """
        key = f"{a.type.value}|{a.source}|{a.duration}"
        used = m.used.get(key)
        remaining = a.duration if used is None else a.duration.minus(used)
        if remaining.value == 0:
            raise ActionRejected("reject.used", source=a.source, used=used, cap=a.duration)
        if requested is None:
            dur = remaining
        elif not dur <= remaining:
            raise ActionRejected("reject.remaining", requested=dur, remaining=remaining, cap=a.duration)
        m.used[key] = dur if used is None else used.plus(dur)
        return dur

    def _execute(self, m: Deadline, a: ActionSpec, codes: set[str], at: datetime, requested,
                 actor: str, source: str) -> ApplyResult:
        src = source or a.source
        derives = a.reverts or a.type is ActionType.FREEZE or (a.new_start and a.new_start != m.start_code)
        if a.type not in (ActionType.NO_EFFECT, ActionType.PROCEDURE_CHANGE) and not derives:
            # The action changes the time limit in place: its own consequence replaces the time limit's
            if a.consequence_text:
                m.consequence = a.consequence_text
            if a.consequence_category:
                m.category = a.consequence_category
        if a.type is ActionType.NO_EFFECT:
            m.attributes -= codes
            text = Joined([Msg("action.no_effect"), a.requirement] if a.requirement else [Msg("action.no_effect")])
            self._log(at, m.case_id, "attribute.no_effect", m.id, actor, src, codes=a.attributes, text=text)
            return ApplyResult(m.id, a, self.labels.fmt(text), text, rejected=True)
        clash = a.excludes & m.attributes
        if clash:
            raise ActionRejected("reject.excluded", codes=a.attributes, other=", ".join(sorted(clash)))
        dur = self._duration_for(a, requested)
        if a.mode is Mode.ADD and a.duration is not None:
            dur = self._check_used(m, a, dur, requested)
        created: list[str] = []
        hp = {"type": a.type, "codes": a.attributes, "source": a.source}
        parts: list = []

        if a.type is ActionType.CONSEQUENCE_SUSPENDED:
            m.suspended_until = a.until
            parts.append(Msg("action.consequence_suspended", {"code": a.until}))
            self._hist(m, at, "text.joined", actor, src, parts=Joined(parts))
        elif a.type is ActionType.POSTPONE:
            m.blocked_until = a.until or "DECISION"
            self._flag(m, Flag.POSTPONED)
            parts.append(Msg("action.postponed"))
            if dur is not None:
                if m.duration is not None and m.duration.comparable(dur) and m.duration < dur:
                    self._flag(m, Flag.EXTENDED)
                m.duration, m.extra = dur, []
                self._recompute(m, at, Msg("history.cap", {**hp, "duration": dur}), actor, src)
                parts.append(Msg("action.postponed_cap", {"duration": dur}))
            if a.review_every:
                r = self._create_review(m, a, at)
                created.append(r.id)
                parts.append(Msg("action.review", {"duration": a.review_every}))
            self._hist(m, at, "text.joined", actor, src, parts=Joined(parts))
        elif a.type is ActionType.PROCEDURE_CHANGE:
            new = self._procedure_change(m, a, dur, at, actor, src)
            created.append(new.id)
            parts.append(Msg("action.procedure_change", {"name": new.name}))
        elif a.mode is Mode.UNTIL_EVENT:
            m.open_until = a.until
            self._flag(m, Flag.OPEN_ENDED)
            self._recompute(m, at, Msg("history.until", {**hp, "code": a.until}), actor, src)
            parts.append(Msg("action.until_event", {"code": a.until}))
        elif derives:
            new = self._derive(m, a, dur, at)
            created.append(new.id)
            if new.status is Status.PENDING:
                parts.append(Msg("action.new_deadline_waiting", {"name": new.name, "code": a.new_start}))
            else:
                parts.append(Msg("action.new_deadline", {"name": new.name}))
        else:
            if a.mode is Mode.ADD:
                if m.duration is not None and m.duration.comparable(dur):
                    m.duration = m.duration.plus(dur)
                else:
                    m.extra.append(dur)
            elif a.mode is not Mode.NONE:
                m.duration, m.extra = dur, []
            if a.type is ActionType.EXTEND:
                self._flag(m, Flag.EXTENDED)
            elif a.type is ActionType.SHORTEN:
                self._flag(m, Flag.SHORTENED)
            self._recompute(m, at, Msg("history.action", hp), actor, src)
            length = self.labels.fmt(m.duration) + "".join(f" + {self.labels.fmt(x)}" for x in m.extra)
            parts.append(Msg("action.changed", {"type": a.type, "duration": length}))
        if a.requirement:
            parts.append(Msg("action.requirement", {"requirement": a.requirement}))
        text = Joined(parts)
        self._log(at, m.case_id, "attribute.applied", m.id, actor, src, codes=a.attributes, name=m.name, text=text,
                  type=a.type, mode=a.mode)
        return ApplyResult(m.id, a, self.labels.fmt(text), text, created)

    def _derive(self, m: Deadline, a: ActionSpec, dur: Duration | None, at: datetime) -> Deadline:
        kind = Kind.BRANCH if a.reverts else Kind.SUCCESSOR
        t = self._tpl(m)
        suffix = self.labels.msg("name.derived_from", codes=a.attributes, code=a.new_start) if a.new_start \
            else self.labels.fmt(a.attributes)
        new = self._instantiate(t, m.case_id, name=self.labels.msg("name.derived", name=self.text(t.name),
                                                                    suffix=suffix),
                                duration=dur, kind=kind, parent=m)
        new.rule, new.jurisdiction = m.rule, m.jurisdiction
        new.attributes = set(m.attributes)
        new.awaiting = [a.new_start] if a.new_start else []
        new.stop_events = list(m.stop_events)
        new.restart_events = list(m.restart_events)
        new.category, new.consequence = m.category, m.consequence
        new.references, new.warning = dict(m.references), m.warning
        if a.consequence_text:
            new.consequence = a.consequence_text
        if a.consequence_category:
            new.category = a.consequence_category
        if kind is Kind.BRANCH:
            new.branch_attrs = set(a.attributes)
            new.reverts_to = m.reverts_to if m.kind is Kind.BRANCH else m.id
            self.deadlines[new.reverts_to].owned_by_branch |= a.attributes
            new.on_expiry = None
        else:
            new.owned_by_branch = set(m.owned_by_branch)
            new.on_expiry = m.on_expiry
        new.parent_runs = a.type is not ActionType.FREEZE
        new.flags = list(m.flags) if kind is Kind.SUCCESSOR else []
        self._flag(new, {ActionType.FREEZE: Flag.FROZEN, ActionType.EXTEND: Flag.EXTENDED,
                         ActionType.SHORTEN: Flag.SHORTENED}.get(a.type, Flag.EXTENDED))
        if a.type is ActionType.FREEZE and m.status in ACTIVE:
            self._flag(m, Flag.FROZEN)
            m.status = Status.FROZEN
            self._hist(m, at, "history.frozen", code=a.new_start)
        m.successor_pending = new.id
        self._hist(new, at, "history.created_by", codes=a.attributes, source=a.source)
        if not a.new_start:
            self._start(new, m.start_at, m.start_code)
        else:
            ev = self._latest_event(m.case_id, [a.new_start])
            if ev and (m.start_at is None or ev.at >= m.start_at):
                self._start(new, ev.at, ev.code)
            else:
                new.status = Status.PENDING
        return new

    def _create_review(self, m: Deadline, a: ActionSpec, at: datetime) -> Deadline:
        tid = f"{m.template_key or m.template_id}:REVIEW"
        if tid not in self.templates:
            parent = self._tpl(m)
            self.add_template(Template(
                id=tid, name=self.labels.msg("name.review", name=self.text(parent.name)),
                framework=parent.framework, act=parent.act, source=a.source or m.source,
                duration=a.review_every, start_codes=[], rule=m.rule, category="NONE_STATED",
                consequence=self.labels.msg("name.review_consequence"),
                restart_events=[a.review_event] if a.review_event else [], stop_events=list(m.stop_events),
                references=dict(m.references), jurisdiction=m.jurisdiction))
        r = self._instantiate(self.templates[tid], m.case_id, kind=Kind.REVIEW, parent=m)
        r.root_id = r.id
        self._start(r, at, None)
        return r

    def _procedure_change(self, m: Deadline, a: ActionSpec, dur: Duration | None, at: datetime,
                          actor: str, source: str) -> Deadline:
        m.status = Status.PROCEDURE_CHANGED
        self._hist(m, at, "history.procedure_change", actor, source, codes=a.attributes, source=a.source)
        if a.target_template and a.target_template in self.templates:
            t = self.templates[a.target_template]
        else:
            tid = f"{m.template_key or m.template_id}:{'+'.join(sorted(a.attributes))}"
            t = self.templates.get(tid)
            if t is None:
                parent = self._tpl(m)
                t = Template(id=tid, name=self.labels.msg("name.procedure_after", name=self.text(parent.name),
                                                          codes=a.attributes),
                             framework=parent.framework, act=parent.act, source=a.source, duration=dur,
                             start_codes=[], rule=m.rule, category="NONE_STATED",
                             references=dict(m.references), jurisdiction=m.jurisdiction)
                self.add_template(t)
        new = self._instantiate(t, m.case_id)
        new.parent_id = m.id
        ev = self._latest_event(m.case_id, t.start_codes)
        if ev:
            self._start(new, ev.at, ev.code)
            code = f"{ev.code} {ev.at:%Y-%m-%d}"
        else:
            self._start(new, m.start_at, m.start_code)
            code = m.start_code
        self._hist(new, at, "history.procedure_new", id=m.id, code=code)
        return new

    # ------------------------------------------------------------------ events
    def record_event(self, code: str, at: datetime, case_id: str, data: dict | None = None,
                     actor: str = "", source: str = "", internal: bool = False) -> Event:
        backdated = not internal and self.now is not None and at < self.now
        if not internal and not backdated:
            self.advance(at)
        ev = Event(code, at, case_id, dict(data or {}), actor, source, internal,
                   registered_at=self.now if backdated else None)
        self.events.append(ev)
        shown = (" " + json.dumps(ev.data, ensure_ascii=False)) if ev.data else ""
        if backdated:
            self._log(at, case_id, "event.recorded_backdated", None, actor, source, code=code, data=shown,
                      registered=self.now)
        else:
            self._log(at, case_id, "event.recorded", None, actor, source, code=code, data=shown)
        for p in self.processes:
            p.handle(self, ev)
        for d in list(self.deadlines.values()):
            if d.case_id != case_id:
                continue
            if d.status is Status.PENDING and code in d.awaiting:
                self._start(d, at, code)
                self._log(at, case_id, "deadline.started", d.id, code=code, name=d.name)
            if code in d.stop_events and d.status in OPEN | {Status.EXPIRED}:
                if d.status is Status.EXPIRED and not (d.end_at and at <= d.end_at):
                    pass    # expired before the event
                elif d.status in PASSED and d.end_at and at <= d.end_at:
                    self._retract(d, ev)
                else:
                    late = d.status in (Status.OVERDUE, Status.CONSEQUENCE_PENDING) or bool(d.end_at and at > d.end_at)
                    d.status = Status.MET_LATE if late else Status.MET
                    self._hist(d, at, "history.met", code=code)
                    self._log(at, case_id, "deadline.met", d.id, code=code, name=d.name)
            if code in d.restart_events and d.status in (Status.RUNNING, Status.OVERDUE):
                self._restart(d, at, code)
            if d.blocked_until == code:
                d.blocked_until = None
                if Flag.POSTPONED in d.flags:
                    d.flags.remove(Flag.POSTPONED)
                self._hist(d, at, "history.postpone_end", code=code)
            if d.suspended_until == code:
                d.suspended_until = None
                if d.status is Status.CONSEQUENCE_PENDING:
                    self._consequence(d, at, code)
            if d.open_until == code and d.status is Status.RUNNING:
                d.open_until = None
                d.end_at = at
                self._hist(d, at, "history.ends_at_event", code=code)
                self._expire(d)
        if backdated:
            self.advance(self.now)
        return ev

    def _retract(self, d: Deadline, ev: Event) -> None:
        """A backdated stop event shows that the time limit was met. The outcome is retracted."""
        d.status = Status.MET
        d.processed = True
        self._hist(d, ev.at, "history.met_backdated", code=ev.code)
        for o in self.outcomes:
            if o.deadline_id == d.id and not o.retracted:
                o.retracted = True
        at = ev.registered_at or ev.at
        self._log(at, d.case_id, "deadline.retracted", d.id, name=d.name, at=ev.at)
        if d.on_expiry:
            self._log(at, d.case_id, "deadline.retract_warning", d.id, code=d.on_expiry)

    # ------------------------------------------------------------------ time and outcomes
    def advance(self, to: datetime) -> None:
        if self.now is not None and to < self.now:
            raise InvalidRequest(f"the clock only moves forward: {to} is before {self.now}")
        while True:
            items = []
            for d in self.deadlines.values():
                if d.status is not Status.RUNNING or d.end_at is None:
                    continue
                if d.end_at < to:
                    items.append((d.end_at, 1, d.id))
                if d.warn_at and not d.warned and d.warn_at <= to and d.warn_at <= d.end_at:
                    items.append((d.warn_at, 0, d.id))
            if not items:
                break
            _, kind, did = min(items)
            if kind == 0:
                self._warn(self.deadlines[did])
            else:
                self._expire(self.deadlines[did])
        for c in self.counters.values():
            end = c.cap_end(to)
            if end is not None and end < to and not c.reported:
                c.reported = True
                self.outcomes.append(Outcome(end, c.case_id, c.id, c.name, c.category, c.consequence,
                                             Status.EXPIRED, self.labels.msg("note.accumulated")))
                self._log(end, c.case_id, "counter.cap_reached", c.id, name=c.name, cap=c.cap)
        self.now = to

    # ------------------------------------------------------------------ monitoring
    def threshold(self, d: Deadline) -> Duration | None:
        """Warning threshold: the time limit's own, the template's, by unit, or the default."""
        if d.warning is not None:
            return d.warning
        t = self.templates.get(d.template_key or d.template_id)
        if t and t.warning is not None:
            return t.warning
        if d.duration is not None and d.duration.unit in self.warning_by_unit:
            return self.warning_by_unit[d.duration.unit]
        return self.warning_default

    def _warn_at(self, d: Deadline) -> datetime | None:
        if d.end_at is None or d.start_at is None or d.backward:
            return None
        thr = self.threshold(d)
        if thr is None:
            return None
        end = d.end_at
        if thr.unit is Unit.HOURS:
            at = end - timedelta(hours=thr.value)
        elif thr.unit is Unit.WORKING_DAYS:
            # Warn at the start of the day when thr working days remain, the end day included
            kinds = self.rule(d).holiday_kinds
            cal = self.calendar(d.jurisdiction)
            day = end.date()
            count = 1 if cal.is_working_day(day, kinds) else 0
            while count < thr.value:
                day -= timedelta(days=1)
                if cal.is_working_day(day, kinds):
                    count += 1
            at = datetime.combine(day, time(0, 0))
        else:
            if thr.unit in (Unit.MONTHS, Unit.YEARS):
                months = thr.value * (12 if thr.unit is Unit.YEARS else 1)
                at = datetime.combine(add_months(end.date(), -months), end.time())
            else:
                at = end - timedelta(days=thr.value * (7 if thr.unit is Unit.WEEKS else 1))
            if end.time() == END_OF_DAY:
                at += timedelta(seconds=1)
        return max(at, d.start_at)

    def level(self, d: Deadline, now: datetime | None = None) -> Level | None:
        """Monitoring level at a point in time. None for time limits that are not monitored."""
        now = now or self.now
        if d.status in PASSED:
            return Level.EXPIRED
        if d.status not in (Status.RUNNING, Status.SHADOWED):
            return None
        if d.end_at is None or now is None:
            return Level.NORMAL
        if now > d.end_at:
            return Level.EXPIRED
        if d.warn_at is not None and now >= d.warn_at:
            return Level.WARNING
        return Level.NORMAL

    def remaining(self, d: Deadline, now: datetime | None = None) -> timedelta | None:
        now = now or self.now
        if d.end_at is None or now is None or d.status not in ACTIVE | {Status.OVERDUE}:
            return None
        return d.end_at - now

    @staticmethod
    def flags(d: Deadline) -> str:
        return ", ".join(f.value for f in d.flags) if d.flags else "NORMAL"

    @staticmethod
    def _flag(d: Deadline, flag: Flag) -> None:
        if flag not in d.flags:
            d.flags.append(flag)

    def _warn(self, d: Deadline) -> None:
        d.warned = True
        thr = self.threshold(d)
        msg = Msg("deadline.warning", {"name": d.name, "threshold": thr, "end": d.end_at})
        self.notices.append(Notice(d.warn_at, d.case_id, d.id, d.name, d.end_at, thr, self.labels.fmt(msg)))
        self._log(d.warn_at, d.case_id, msg.code, d.id, **msg.params)
        t = self.templates.get(d.template_key or d.template_id)
        if t and t.on_warning:
            self.record_event(t.on_warning, d.warn_at, d.case_id, {"deadline": d.id}, internal=True)

    def _expire(self, d: Deadline) -> None:
        at = d.end_at
        if d.suspended_until:
            d.status = Status.CONSEQUENCE_PENDING
            text = self.labels.msg("outcome.pending", code=d.suspended_until)
            self.outcomes.append(Outcome(at, d.case_id, d.id, d.name, d.category, text, d.status))
            self._log(at, d.case_id, "deadline.consequence_pending", d.id, name=d.name, code=d.suspended_until)
        else:
            self._consequence(d, at, None)
        if d.kind is Kind.BRANCH:
            owner = self.deadlines[d.reverts_to]
            for x in self.lineage(owner.root_id):
                if x.status is Status.SHADOWED:
                    x.status = Status.RUNNING
                    self._hist(x, at, "history.reverted", id=d.id)
                    self._log(at, d.case_id, "deadline.reverted", x.id, name=x.name)
        if d.successor_pending:
            s = self.deadlines[d.successor_pending]
            if s.status is Status.PENDING and s.parent_runs:
                s.status = Status.CANCELLED
                self._hist(s, at, "history.cancelled")
                self._log(at, d.case_id, "deadline.cancelled", s.id, name=s.name)

    def _consequence(self, d: Deadline, at: datetime, code: str | None) -> None:
        cat = self.cfg.categories.get(d.category)
        # The obligation remains when the text says so, or when it states no consequence (keeps_open).
        d.status = Status.OVERDUE if cat and cat.keeps_open else Status.EXPIRED
        notes = []
        if cat and cat.hard_limit:
            notes.append(self.labels.msg("note.hard_limit"))
        if d.blocked_until:
            notes.append(self.labels.msg("note.postponed", code=d.blocked_until))
        self.outcomes.append(Outcome(at, d.case_id, d.id, d.name, d.category, d.consequence, d.status,
                                     ". ".join(notes)))
        p = {"name": d.name, "category": d.category, "text": d.consequence}
        if code:
            self._log(at, d.case_id, "deadline.consequence_now", d.id, code=code, **p)
        else:
            self._log(at, d.case_id, "deadline.passed", d.id, **p)
        d.processed = True
        if d.on_expiry:
            self.record_event(d.on_expiry, at, d.case_id, {"deadline": d.id}, internal=True)

    # ------------------------------------------------------------------ counters
    def counter(self, counter_id: str, case_id: str) -> Counter:
        key = (case_id, counter_id)
        if key not in self.counters:
            spec = self.counter_defs.get(counter_id)
            if spec is None:
                raise InvalidRequest(f"unknown counter: {counter_id}")
            self.counters[key] = Counter(
                id=counter_id, case_id=case_id, name=self.text(spec["name"]), cap=spec["cap"],
                source=spec.get("source", ""), category=spec.get("category", "PROHIBITION"),
                consequence=spec.get("consequence") or self.labels.msg("counter.default_consequence"))
        return self.counters[key]

    # ------------------------------------------------------------------ follow-up
    def upcoming(self, now: datetime, within, case_id: str | None = None) -> list[Deadline]:
        horizon = compute_end(now, Duration.of(within), CalcRule("HORIZON", roll="none"), self.calendar()).end
        hits = [d for d in self.deadlines.values()
                if d.status is Status.RUNNING and d.end_at and now <= d.end_at <= horizon
                and (case_id is None or d.case_id == case_id)]
        return sorted(hits, key=lambda d: d.end_at)

    def stop_matching(self, case_id: str, pattern: str, at: datetime, status: Status = Status.STOPPED,
                      reason: str = "", except_pattern: str | None = None) -> list[Deadline]:
        hit = []
        for d in self.deadlines.values():
            if except_pattern and fnmatch.fnmatchcase(d.template_id, except_pattern):
                continue
            if d.case_id == case_id and d.status in OPEN and fnmatch.fnmatchcase(d.template_id, pattern):
                d.status = status
                self._hist(d, at, "history.stopped", reason=reason or status)
                hit.append(d)
                self._log(at, case_id, "deadline.stopped", d.id, status=status, name=d.name, reason=reason)
        return hit

    # ------------------------------------------------------------------ log
    # Positional parameters have leading underscores so that message parameters may be called
    # code, at, source and so on.
    def _log(self, _at, _case, _code, _deadline=None, _actor="", _source="", **params) -> None:
        self.audit.append(AuditEntry(_at, _case, _code, params, self.labels.msg(_code, **params), _deadline,
                                     _actor, _source))

    def _hist(self, _d: Deadline, _at, _code: str, _actor: str = "", _source: str = "", _before=None,
              _after=None, **params) -> None:
        _d.history.append(HistoryEntry(_at, _code, params, self.labels.msg(_code, **params), _actor, _source,
                                       _before, _after))

    # ------------------------------------------------------------------ snapshot
    def snapshot(self, language: str | None = None, case_id: str | None = None) -> dict:
        """The state as JSON-ready data. Texts are rendered in the given language."""
        lab = self.cfg.label(language) if language else self.labels

        def dt(x):
            return x.isoformat(sep=" ") if x else None

        def mine(cid):
            return case_id is None or cid == case_id

        def entry(e):
            return {"at": dt(e.at), "code": e.code, "params": jsonable(e.params), "text": lab.msg(e.code, **e.params)}

        out = {
            "now": dt(self.now),
            "language": lab.language,
            "config_version": self.cfg.config_version,
            "deadlines": [],
        }
        for d in self.deadlines.values():
            if not mine(d.case_id):
                continue
            lvl = self.level(d)
            out["deadlines"].append({
                "id": d.id, "case": d.case_id, "template": d.template_id, "template_version": d.template_version,
                "name": d.name, "kind": d.kind.value,
                "status": d.status.value, "level": lvl.value if lvl else None, "flags": [f.value for f in d.flags],
                "start": dt(d.start_at), "start_code": d.start_code, "end": dt(d.end_at),
                "duration": d.duration.to_pair() if d.duration else None, "extra": [x.to_pair() for x in d.extra],
                "rule": d.rule, "jurisdiction": d.jurisdiction, "attributes": sorted(d.attributes),
                "consequence": {"category": d.category, "label": lab.category(d.category),
                                "text": lab.text(d.consequence)},
                "parent": d.parent_id, "reverts_to": d.reverts_to, "awaiting": d.awaiting,
                "postponed_until": d.blocked_until, "consequence_suspended_until": d.suspended_until,
                "target_end": dt(d.target_end), "warn_at": dt(d.warn_at),
                "warning_threshold": self.threshold(d).to_pair() if d.end_at and self.threshold(d) else None,
                "references": d.references, "steps": d.steps,
                "labels": self._labels(d, lab),
                "history": [{**entry(h), "end_before": dt(h.end_before), "end_after": dt(h.end_after),
                             "actor": h.actor, "source": h.source} for h in d.history],
            })
        out["counters"] = [{"id": c.id, "case": c.case_id, "name": c.name, "cap": c.cap.to_pair(),
                            "cap_reached_at": dt(c.cap_end()), "periods": [[dt(s), dt(e)] for s, e in c.periods]}
                           for c in self.counters.values() if mine(c.case_id)]
        out["events"] = [{"code": e.code, "at": dt(e.at), "case": e.case_id, "data": e.data, "internal": e.internal,
                          "registered_at": dt(e.registered_at)} for e in self.events if mine(e.case_id)]
        out["warnings"] = [{"at": dt(n.at), "case": n.case_id, "deadline": n.deadline_id, "end": dt(n.end_at),
                            "threshold": n.threshold.to_pair(),
                            "text": lab.msg("deadline.warning", name=n.name, threshold=n.threshold, end=n.end_at)}
                           for n in self.notices if mine(n.case_id)]
        out["outcomes"] = [{"at": dt(o.at), "case": o.case_id, "deadline": o.deadline_id, "name": o.name,
                            "category": o.category, "label": lab.category(o.category), "text": lab.text(o.text),
                            "status": o.status.value, "note": o.note, "retracted": o.retracted}
                           for o in self.outcomes if mine(o.case_id)]
        out["log"] = [{**entry(a), "case": a.case_id, "deadline": a.deadline_id, "actor": a.actor,
                       "source": a.source} for a in self.audit if mine(a.case_id)]
        return out

    def _labels(self, d: Deadline, lab: Labels) -> dict:
        """Display texts for the ids of a time limit. None means an id without a text (unknown id)."""
        t = self.templates.get(d.template_key or d.template_id)
        codes = [c for c in [d.start_code] + list(d.awaiting) + d.stop_events + d.restart_events if c]
        return {
            "description": lab.text(t.description) if t else "",
            "references": {k: self.cfg.reference_label(k, v, lab.language) for k, v in d.references.items()},
            "codes": {c: self.cfg.code_text(c, lab.language) or None for c in codes},
            "attributes": {c: self.cfg.code_text(c, lab.language) or None for c in sorted(d.attributes)},
        }

    def save(self, path: str, language: str | None = None) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.snapshot(language), f, ensure_ascii=False, indent=2)
