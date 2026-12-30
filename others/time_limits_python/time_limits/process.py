"""Event-driven processes.

A process has its own templates and counters, and rules for what happens when an event
occurs. Example: the detention process (config/processes/detention.yaml) listens to decision
events and starts, restarts and stops clocks.

    process: DETENTION
    name: {sv: Förvar, en: Detention}
    jurisdiction: SE                    # default for the process templates
    rule: SE_STATUTORY                  # default calculation rule for the process templates
    references: {domain_start: DETENTION, domain_end: DETENTION}
    templates: [...]                    # same format as in a framework
    counters:
      - {id: FV-K5, name: ..., cap: [24, months], source: ..., category: PROHIBITION, consequence: ...}
    handlers:                           # not "on": YAML reads on as true
      BH-VERKST:                        # event code
        - stop: "FV-K1-*"               # template id pattern (shell wildcards)
          except: "FV-K1-{ground}"      # do not stop this one
          status: SUPERSEDED
        - start: "FV-K1-{ground}"       # {field} comes from the event data
          if_missing: true              # start only if it is not already open
        - start_or_restart: FV-K2
          when: {ground: [FG-03, FG-09b]}   # condition on the event data
        - attribute: SÄRSK
          target: FV-K3
        - open: FV-BARN                 # counters
        - close: FV-BARN
        - reset: FV-BARN
        - extend_cap: FV-BARN
          cap: [6, months]
        - emit: BH-FRIGIVEN             # new event
"""
from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass, field

from .duration import Duration
from .model import OPEN, Event, Status, Template
from .templates import parse_template

OPS = {"stop", "except", "status", "start", "if_missing", "restart", "start_or_restart", "attribute", "target",
       "requested", "open", "close", "reset", "extend_cap", "cap", "emit", "when"}


@dataclass
class Process:
    id: str
    name: object
    templates: dict[str, Template] = field(default_factory=dict)
    counters: dict[str, dict] = field(default_factory=dict)
    on: dict[str, list[dict]] = field(default_factory=dict)

    @classmethod
    def from_config(cls, raw: dict) -> "Process":
        pid = raw["process"]
        templates = {}
        for t in raw.get("templates", []) or []:
            t = dict(t)
            t.setdefault("act", raw.get("act", pid))
            if raw.get("jurisdiction"):
                t.setdefault("jurisdiction", raw["jurisdiction"])
            refs = dict(raw.get("references") or {})
            refs.update(t.get("references") or {})
            refs.setdefault("process", pid)
            t["references"] = refs
            tpl = parse_template(t, f"process:{pid}", raw.get("rule"))
            templates[tpl.id] = tpl
        counters = {}
        for c in raw.get("counters", []) or []:
            counters[c["id"]] = {"id": c["id"], "name": c.get("name", c["id"]), "cap": Duration.of(c["cap"]),
                                 "source": str(c.get("source", "")), "category": c.get("category", "PROHIBITION"),
                                 "consequence": c.get("consequence")}
        if True in raw or "on" in raw:
            raise ValueError(f"process {pid}: use handlers, not on (YAML reads on as true)")
        on = {code: list(ops or []) for code, ops in (raw.get("handlers") or {}).items()}
        for code, ops in on.items():
            for op in ops:
                unknown = set(op) - OPS
                if unknown:
                    raise ValueError(f"process {pid}, event {code}: unknown operations {sorted(unknown)}")
        return cls(pid, raw.get("name", pid), templates, counters, on)

    def validate(self, cfg) -> list[str]:
        errors = []
        for code, ops in self.on.items():
            for op in ops:
                for key in ("start", "start_or_restart"):
                    tid = op.get(key)
                    if tid and "{" not in tid and tid not in cfg.templates:
                        errors.append(f"process {self.id}, event {code}: unknown template {tid}")
                for key in ("open", "close", "reset", "extend_cap"):
                    cid = op.get(key)
                    if cid and "{" not in cid and cid not in self.counters:
                        errors.append(f"process {self.id}, event {code}: unknown counter {cid}")
                if "status" in op and op["status"] not in Status.__members__:
                    errors.append(f"process {self.id}, event {code}: unknown status {op['status']}")
        return errors

    # ------------------------------------------------------------------
    def handle(self, engine, ev: Event) -> None:
        for op in self.on.get(ev.code, []):
            if _condition(op.get("when"), ev.data):
                self._run(engine, ev, op)

    def _run(self, engine, ev: Event, op: dict) -> None:
        case, at = ev.case_id, ev.at
        reason = f"{self.id}: {ev.code}"
        p = {"process": self.id}
        if "stop" in op:
            status = Status(op.get("status", Status.STOPPED.value))
            except_ = _fmt(op["except"], ev) if op.get("except") else None
            engine.stop_matching(case, _fmt(op["stop"], ev), at, status, reason, except_)
        if "start" in op:
            tid = _fmt(op["start"], ev)
            running = [d for d in engine.deadlines.values()
                       if d.case_id == case and d.template_id == tid and d.status in OPEN]
            if op.get("if_missing") and running:
                engine._log(at, case, "process.already_running", template=tid, **p)
            elif tid in engine.templates:
                engine.create(tid, case, start_at=at, start_code=ev.code, data=ev.data)
            else:
                engine._log(at, case, "process.no_template", template=tid, **p)
        for key in ("restart", "start_or_restart"):
            if key in op:
                pattern = _fmt(op[key], ev)
                hits = [d for d in engine.deadlines.values()
                        if d.case_id == case and d.status in OPEN and fnmatch.fnmatchcase(d.template_id, pattern)]
                for d in hits:
                    engine._restart(d, at, ev.code)
                if not hits and key == "start_or_restart":
                    engine.create(pattern, case, start_at=at, start_code=ev.code, data=ev.data)
        if "attribute" in op:
            pattern = _fmt(op["target"], ev)
            roots = {d.root_id for d in engine.deadlines.values()
                     if d.case_id == case and d.status in OPEN and fnmatch.fnmatchcase(d.template_id, pattern)}
            for r in sorted(roots):
                engine.apply_attribute(r, op["attribute"], requested=op.get("requested"), actor=self.id,
                                       source=ev.code)
        if "open" in op:
            cid = _fmt(op["open"], ev)
            engine.counter(cid, case).open(at)
            engine._log(at, case, "counter.opened", id=cid, **p)
        if "close" in op:
            cid = _fmt(op["close"], ev)
            acc = engine.counters.get((case, cid))
            if acc and acc.is_open:
                acc.close(at)
                engine._log(at, case, "counter.closed", id=cid, **p)
        if "reset" in op:
            cid = _fmt(op["reset"], ev)
            engine.counter(cid, case).reset(at)
            engine._log(at, case, "counter.reset", id=cid, **p)
        if "extend_cap" in op:
            cid = _fmt(op["extend_cap"], ev)
            cap = Duration.of(op["cap"])
            engine.counter(cid, case).extend_cap(cap)
            engine._log(at, case, "counter.cap_extended", id=cid, cap=cap, **p)
        if "emit" in op:
            engine.record_event(_fmt(op["emit"], ev), at, case, dict(ev.data), actor=self.id,
                                source=ev.code, internal=True)


_FIELD = re.compile(r"\{(\w+)\}")


def _fmt(text: str, ev: Event) -> str:
    def sub(m):
        key = m.group(1)
        if key not in ev.data:
            raise KeyError(f"the event {ev.code} has no field {key!r}, needed for {text!r}")
        return str(ev.data[key])
    return _FIELD.sub(sub, str(text))


def _condition(cond, data: dict) -> bool:
    if not cond:
        return True
    for key, want in cond.items():
        val = data.get(key)
        if isinstance(want, list):
            if val not in want:
                return False
        elif val != want:
            return False
    return True
