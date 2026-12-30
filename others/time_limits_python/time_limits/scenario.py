"""Runs a scenario from YAML and checks the expected results.

Format, see examples/README.md. In short:

    name: Transfer when the person absconds
    case: A-1
    language: sv                        # language of the output (default from settings)
    calendar: {holidays: {2027-06-07: Extra holiday}}     # optional, default jurisdiction
    warnings: {default: [7, days], by_unit: {hours: [12, hours]}}   # optional
    steps:
      - time: 2027-03-01 09:00
        create: F-AMMR-46               # template id
        start_code: S-GODT
      - time: 2027-05-10
        attribute: AVVIK
        deadline: F-AMMR-46
      - time: 2027-05-15
        event: S-UNDERR
      - expect: {deadline: F-AMMR-46, end: 2030-05-15, status: RUNNING}
      - report: true

Times without a clock time mean 12:00.

Two modes:
    direct    the engine in memory
    service   every step is a command to the service (SQLite in memory). The checks run on the
              case rebuilt from the command log, and the final state is compared with direct mode.
"""
from __future__ import annotations

from datetime import date, time
from pathlib import Path

import yaml

from . import commands
from .commands import parse_time
from .config import Config, load_config
from .engine import Engine
from .model import Status

STEP_KEYS = {"time", "tick", "occurred", "create", "wait", "start_code", "warning", "references", "adhoc",
             "attribute", "deadline", "requested", "expect_rejection", "event", "data", "actor", "client", "key",
             "expect", "expect_outcome", "expect_warning", "expect_counter", "expect_error", "expect_reply",
             "expect_log", "expect_find", "expect_outbox", "expect_case", "report", "run", "expect_exit",
             "expect_output", "expect_no_output", "note", "define_template", "publish_template",
             "retire_template", "template_version", "expect_catalog", "expect_labels", "rollup", "expect_stats"}


class ScenarioResult:
    def __init__(self, name: str):
        self.name = name
        self.checks: list[tuple[bool, str]] = []
        self.lines: list[str] = []

    @property
    def ok(self) -> bool:
        return all(ok for ok, _ in self.checks)


def _end(x) -> str | None:
    if x is None:
        return None
    return f"{x:%Y-%m-%d}" if x.time() == time(23, 59, 59) else f"{x:%Y-%m-%d %H:%M}"


def _tid(deadline_id: str) -> str:
    return deadline_id.split("/", 1)[1].rsplit("#", 1)[0]


def report(engine: Engine, case: str | None = None) -> list[str]:
    lab = engine.labels
    out = [f"{lab.msg('report.deadline'):<50} {lab.msg('report.status'):<16} {lab.msg('report.level'):<9} "
           f"{lab.msg('report.flags'):<20} {lab.msg('report.start'):<17} {lab.msg('report.end'):<24} "
           f"{lab.msg('report.warn_from'):<17} {lab.msg('report.attributes')}"]
    for d in engine.deadlines.values():
        if case is not None and d.case_id != case:
            continue
        name = (d.name[:47] + "…") if len(d.name) > 48 else d.name
        start = f"{d.start_at:%Y-%m-%d %H:%M}" if d.start_at else lab.msg("report.waiting") + " " + ",".join(d.awaiting)
        lvl = engine.level(d)
        end = "—" if d.end_at is None else (
            f"{d.end_at:%Y-%m-%d} ({lab.msg('report.end_of_day')})" if d.end_at.time() == time(23, 59, 59)
            else f"{d.end_at:%Y-%m-%d %H:%M}")
        warn = f"{d.warn_at:%Y-%m-%d %H:%M}" if d.warn_at and d.status in (Status.RUNNING, Status.SHADOWED) else ""
        flags = ", ".join(lab.enum("flag", f) for f in d.flags) if d.flags else lab.enum("flag", "NORMAL")
        out.append(f"{name:<50} {lab.enum('status', d.status):<16} {(lab.enum('level', lvl) if lvl else '—'):<9} "
                   f"{flags:<20} {start:<17} {end:<24} {warn:<17} {','.join(sorted(d.attributes))}")
    for c in engine.counters.values():
        if case is not None and c.case_id != case:
            continue
        used = c.consumed(engine.now)
        end = c.cap_end(engine.now)
        out.append(lab.msg("report.counter", name=c.name, days=used.days, hours=used.seconds // 3600, cap=c.cap)
                   + (lab.msg("report.counter_cap", at=f"{end:%Y-%m-%d %H:%M}") if end else lab.msg("report.counter_idle")))
    ns = [n for n in engine.notices if case is None or n.case_id == case]
    if ns:
        out.append(lab.msg("report.warnings"))
        for n in ns:
            out.append(f"  {n.at:%Y-%m-%d %H:%M}  {n.name}: {n.text}")
    outs = [o for o in engine.outcomes if case is None or o.case_id == case]
    if outs:
        out.append(lab.msg("report.outcomes"))
        for o in outs:
            out.append(f"  {o.at:%Y-%m-%d %H:%M}  {lab.category(o.category):<26} {o.name}: {lab.text(o.text)}"
                       + (f" [{o.note}]" if o.note else "") + (f" [{lab.msg('report.retracted')}]" if o.retracted else ""))
    return out


# ---------------------------------------------------------------------- drivers
class _Direct:
    mode = "direct"

    def __init__(self, factory, case):
        self.engine = factory(None)
        self.case = case

    def run(self, cmd: dict, now, client=None, key=None) -> dict:
        return commands.apply(self.engine, self.case, commands.normalize(cmd))

    def tick(self, now) -> None:
        self.engine.advance(now)

    def current(self) -> Engine:
        return self.engine

    def find(self, spec: dict) -> list:
        extra = set(spec) - {"status", "template", "references", "count"}
        if extra:
            raise ValueError(f"expect_find with {sorted(extra)} needs mode: service")
        return [d.id for d in self.engine.find(None, spec.get("status"), spec.get("template"), spec.get("references"))]


class _Service:
    mode = "service"

    def __init__(self, factory, case, cfg):
        from .service import Service
        from .store import SqliteStore
        self.now = None
        self.svc = Service(SqliteStore(":memory:"), cfg, clock=lambda: self.now, engine_factory=factory)
        self.case = case
        self.live = factory(cfg)       # the same commands applied in memory, without the database
        self.applied = 0

    def _sync(self) -> None:
        self.svc.prepare(self.live)
        stored = self.svc.store.commands(self.case)
        for c in stored[self.applied:]:
            commands.apply(self.live, self.case, c["command"])
        self.applied = len(stored)

    def run(self, cmd: dict, now, client=None, key=None) -> dict:
        self.now = now
        try:
            return self.svc.execute(client or "scenario", self.case, cmd, idempotency_key=key)
        finally:
            self._sync()

    def tick(self, now) -> None:
        self.now = now
        self.svc.tick(now)
        self._sync()

    def current(self) -> Engine:
        return self.svc.engine_for(self.case)

    def find(self, spec: dict) -> list:
        return [d["id"] for d in self.svc.find(status=spec.get("status"), template=spec.get("template"),
                                               references=spec.get("references"), text=spec.get("text"),
                                               level=spec.get("level"), due_before=spec.get("due_before"),
                                               flags=spec.get("flags"))]


def _factory(cfg: Config, raw: dict):
    cal_cfg = raw.get("calendar") or {}
    warnings = raw.get("warnings") or {}

    def make(_cfg=None) -> Engine:
        e = Engine(cfg, raw.get("language"))
        for k, v in (cal_cfg.get("holidays") or {}).items():
            e.calendar(cal_cfg.get("jurisdiction")).add_holiday(date.fromisoformat(str(k)), str(v))
        if warnings:
            e.configure_warnings(warnings.get("default"), warnings.get("by_unit"))
        return e
    return make


SERVICE_ONLY = {"client", "key", "expect_reply", "expect_outbox", "expect_case", "define_template",
                "publish_template", "retire_template", "expect_catalog", "rollup", "expect_stats"}


def modes_of(raw: dict) -> list[str]:
    """The modes a scenario runs in: direct, service or both (default)."""
    m = raw.get("mode", "both")
    if m not in ("both", "direct", "service"):
        raise ValueError(f"mode must be both, direct or service: {m!r}")
    return ["direct", "service"] if m == "both" else [m]


def _run_cli(step: dict, check, emit) -> None:
    """A step with run: [arguments]. Runs a command in the app folder and checks its output.
    The code lives in another folder: tools/ paths and the time_limits package are found from there."""
    import os
    import subprocess
    import sys
    from .config import APP_ROOT, CODE_ROOT
    args = [sys.executable if a == "python" else str(a) for a in step["run"]]
    args = [str(CODE_ROOT / a) if a.startswith("tools/") else a for a in args]
    path = os.pathsep.join(p for p in (str(CODE_ROOT), os.environ.get("PYTHONPATH", "")) if p)
    proc = subprocess.run(args, cwd=APP_ROOT, capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": path})
    out = proc.stdout + proc.stderr
    shown = " ".join(str(a) for a in step["run"])
    emit(f"  $ {shown}")
    want_exit = step.get("expect_exit", 0)
    check(proc.returncode == want_exit, f"exit {proc.returncode}, expected {want_exit}")
    for text in _as_list(step.get("expect_output")):
        check(text in out, f"output contains {text!r}")
    for text in _as_list(step.get("expect_no_output")):
        check(text not in out, f"output does not contain {text!r}")


def _as_list(x) -> list:
    if x is None:
        return []
    return list(x) if isinstance(x, list) else [x]


def _error_spec(spec) -> tuple[str, str | None]:
    if isinstance(spec, dict):
        return spec["type"], spec.get("contains")
    return str(spec), None


def run_file(path: str | Path, verbose: bool = True, mode: str = "direct", config: Config | None = None) -> ScenarioResult:
    path = Path(path)
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    cfg = config or load_config()
    if raw.get("statistics"):
        import dataclasses
        cfg = dataclasses.replace(cfg, statistics={**cfg.statistics, **raw["statistics"]})
    title = raw.get("name", path.stem)
    res = ScenarioResult(f"{raw['id']} {title}" if raw.get("id") else title)
    case = str(raw.get("case", "CASE"))
    factory = _factory(cfg, raw)
    drv = _Service(factory, case, cfg) if mode == "service" else _Direct(factory, case)
    lab = factory().labels
    now = None
    seen = 0

    def emit(text: str):
        res.lines.append(text)
        if verbose:
            print(text)

    def check(ok: bool, msg: str):
        res.checks.append((ok, msg))
        emit(f"  {lab.msg('check.ok') if ok else lab.msg('check.fail')} {msg}")

    emit(f"=== {res.name} ===" + (" [service]" if mode == "service" else ""))
    if raw.get("description"):
        emit(raw["description"].strip())
    for i, step in enumerate(raw.get("steps", [])):
        where = f"{path.name} step {i + 1}"
        unknown = set(step) - STEP_KEYS
        if unknown:
            raise ValueError(f"{where}: unknown keys {sorted(unknown)}")
        if mode == "direct" and SERVICE_ONLY & set(step):
            raise ValueError(f"{where}: {sorted(SERVICE_ONLY & set(step))} need mode: service")
        if "run" in step:
            if mode == "direct" or "direct" not in modes_of(raw):
                _run_cli(step, check, emit)
            continue
        if "time" in step:
            now = parse_time(step["time"])
            if step.get("rollup"):
                drv.now = now
                r = drv.svc.daily_rollup(now)
                drv._sync()
                emit(f"  daily rollup {r['day']}: {r['time_limits']} time limits in {r['rows']} rows")
            elif step.get("tick"):
                drv.tick(now)
            else:
                drv.run({"type": "advance", "at": now}, now)
        base = {"at": now}
        if "occurred" in step:
            base["occurred"] = parse_time(step["occurred"])
        if step.get("actor"):
            base["actor"] = step["actor"]
        cmd = None
        mgmt = None
        if "define_template" in step:
            mgmt = lambda: drv.svc.save_template(step.get("client") or "scenario", step["define_template"])  # noqa: E731
        elif "publish_template" in step:
            spec = step["publish_template"]
            tid, ver = (spec["id"], spec.get("version")) if isinstance(spec, dict) else (spec, None)
            mgmt = lambda: drv.svc.publish_template(step.get("client") or "scenario", tid, ver)  # noqa: E731
        elif "retire_template" in step:
            mgmt = lambda: drv.svc.retire_template(step.get("client") or "scenario", step["retire_template"])  # noqa: E731
        if "create" in step:
            cmd = {**base, "type": "create", "template": step["create"], "start_code": step.get("start_code"),
                   "wait": bool(step.get("wait")), "warning": step.get("warning"),
                   "references": step.get("references")}
            if step.get("template_version") is not None:
                cmd["template_version"] = step["template_version"]
        elif "adhoc" in step:
            cmd = {**base, "type": "adhoc", **step["adhoc"]}
        elif "attribute" in step:
            cmd = {**base, "type": "attribute", "deadline": step["deadline"], "codes": step["attribute"],
                   "requested": step.get("requested")}
        elif "event" in step:
            cmd = {**base, "type": "event", "code": step["event"], "data": step.get("data") or {}}
        result = None
        if mgmt is not None:
            if "expect_error" in step:
                want, contains = _error_spec(step["expect_error"])
                try:
                    result = mgmt()
                    check(False, f"no error, expected {want}")
                except Exception as exc:      # noqa: BLE001
                    got = type(exc).__name__
                    ok = got == want and (contains is None or contains in str(exc))
                    check(ok, f"error {got}: {exc}" + ("" if ok else f" (expected {want}"
                                                        + (f" containing {contains!r}" if contains else "") + ")"))
            else:
                result = mgmt()
                emit(f"  template {result['id']} version {result['version']}: {result['status']}"
                     + "".join(f"\n    note: {n}" for n in result.get("notes", [])))
        if cmd is not None:
            if "expect_error" in step:
                want, contains = _error_spec(step["expect_error"])
                try:
                    result = drv.run(cmd, now, step.get("client"), step.get("key"))
                    check(False, f"no error, expected {want}")
                except Exception as exc:      # noqa: BLE001 - the test decides which errors are expected
                    got = type(exc).__name__
                    ok = got == want and (contains is None or contains in str(exc))
                    check(ok, f"error {got}: {exc}" + ("" if ok else f" (expected {want}"
                                                        + (f" containing {contains!r}" if contains else "") + ")"))
            else:
                result = drv.run(cmd, now, step.get("client"), step.get("key"))
        if "expect_rejection" in step:
            rejected = [r for r in (result or {}).get("results", []) if r["rejected"]]
            want = bool(step["expect_rejection"])
            check(bool(rejected) == want, (f"rejected: {rejected[0]['text']}" if rejected else "not rejected")
                  + f" (expected: {'rejected' if want else 'not rejected'})")
        if "expect_reply" in step:
            spec = step["expect_reply"]
            bad = {k: (result or {}).get(k) for k, v in spec.items() if (result or {}).get(k) != v}
            check(not bad, f"reply {_spec(spec)}" + (f" — got {_spec(bad)}" if bad else ""))
        engine = drv.current()
        new_log = engine.audit[seen:]
        for entry in new_log:
            emit(f"  {entry.at:%Y-%m-%d %H:%M}  {entry.text}" if entry.at else f"  {entry.text}")
        seen = len(engine.audit)
        for text in _as_list(step.get("expect_log")):
            check(any(text in e.text for e in engine.audit if e.case_id == case), f"log contains {text!r}")
        if "expect" in step:
            for spec in _as_list(step["expect"]):
                _check(engine, case, spec, check)
        if "expect_outcome" in step:
            spec = step["expect_outcome"]
            outs = [o for o in engine.outcomes if o.case_id == case and not o.retracted
                    and (not spec.get("category") or o.category == spec["category"])
                    and (not spec.get("deadline") or _tid(o.deadline_id) == spec["deadline"])
                    and (not spec.get("status") or o.status.value == spec["status"])]
            ok = len(outs) == spec.get("count", 1)
            if ok and spec.get("date"):
                ok = f"{outs[-1].at:%Y-%m-%d}" == str(spec["date"])
            check(ok, f"outcome {_spec(spec)}: {len(outs)}" + (f", last {outs[-1].at:%Y-%m-%d}" if outs else ""))
        if "expect_warning" in step:
            spec = step["expect_warning"]
            ns = [n for n in engine.notices if n.case_id == case
                  and (not spec.get("deadline") or _tid(n.deadline_id) == spec["deadline"])]
            ok = len(ns) == spec.get("count", 1)
            if ok and spec.get("date"):
                ok = f"{ns[-1].at:%Y-%m-%d}" == str(spec["date"])
            check(ok, f"warning {_spec(spec)}: {len(ns)}" + (f", last {ns[-1].at:%Y-%m-%d %H:%M}" if ns else ""))
        if "expect_counter" in step:
            spec = step["expect_counter"]
            c = engine.counters.get((case, spec["id"]))
            end = c.cap_end(engine.now) if c else None
            got = f"{end:%Y-%m-%d}" if end else None
            want = str(spec["cap_reached"]) if spec.get("cap_reached") else None
            check(got == want, f"counter {spec['id']}: cap reached {got}, expected {want}")
        if "expect_find" in step:
            spec = step["expect_find"]
            hits = drv.find(spec)
            check(len(hits) == spec.get("count", 1), f"find {_spec(spec)}: {len(hits)}")
        if "expect_catalog" in step:
            spec = step["expect_catalog"]
            cat = drv.svc.catalog(step.get("client") or "scenario", raw.get("language"))
            hits = [t for t in cat["templates"] if t["id"] == spec["template"]]
            problems = []
            if bool(hits) != spec.get("present", True):
                problems.append(f"present {bool(hits)}")
            if hits:
                t = hits[0]
                for key in ("version", "status", "name", "description", "origin"):
                    if key in spec and t.get(key) != spec[key]:
                        problems.append(f"{key} {t.get(key)!r}")
                for text in _as_list(spec.get("action_labels")):
                    labels = [x["label"] for a in t["actions"] for x in a["attributes"]]
                    if text not in labels:
                        problems.append(f"no action labelled {text!r} (has {labels})")
                for key, want in (spec.get("reference_labels") or {}).items():
                    got = next((r["label"] for r in t["references"] if r["type"] == key), "—")
                    if got != want:
                        problems.append(f"reference {key} label {got!r}")
            check(not problems, f"catalog {_spec(spec)}" + (f" — {'; '.join(problems)}" if problems else ""))
        if "expect_labels" in step:
            spec = step["expect_labels"]
            snap = engine.snapshot(raw.get("language"), case)
            d = engine.resolve(spec["deadline"], case)
            row = next(x for x in snap["deadlines"] if x["id"] == d.id)
            problems = []
            for group in ("references", "codes", "attributes"):
                for key, want in (spec.get(group) or {}).items():
                    got = row["labels"][group].get(key, "missing")
                    if got != want:
                        problems.append(f"{group}.{key} {got!r}, expected {want!r}")
            if "description" in spec and row["labels"]["description"] != spec["description"]:
                problems.append(f"description {row['labels']['description']!r}")
            if "template_version" in spec and row["template_version"] != spec["template_version"]:
                problems.append(f"template_version {row['template_version']}")
            check(not problems, f"labels {spec['deadline']}" + (f" — {'; '.join(problems)}" if problems else ""))
        if "expect_stats" in step:
            _check_stats(drv.svc, step["expect_stats"], check)
        if "expect_outbox" in step:
            spec = step["expect_outbox"]
            box = drv.svc.store.outbox(case)
            kinds = [m["kind"] for m in box]
            ok = len(box) == spec.get("count", len(box)) and (not spec.get("kinds") or kinds == spec["kinds"])
            check(ok, f"outbox {_spec(spec)}: {len(box)} {kinds}")
        if "expect_case" in step:
            spec = step["expect_case"]
            row = drv.svc.store.get_case(case) or {}
            got = {"commands": len(drv.svc.store.commands(case)),
                   "next_due": (row.get("next_due") or "")[:16] or None,
                   "clock": (row.get("clock") or "")[:16] or None,
                   "exists": bool(row)}
            bad = {k: got.get(k) for k, v in spec.items() if (str(got.get(k)) if got.get(k) is not None else None)
                   != (str(v) if v is not None else None)}
            check(not bad, f"case {_spec(spec)}" + (f" — got {_spec(bad)}" if bad else ""))
        if step.get("report"):
            for line in report(engine, case):
                emit("  " + line)
    final = drv.current()
    if mode == "service":
        same = drv.live.snapshot() == final.snapshot()
        check(same, "replay: the case rebuilt from the database equals the engine in memory")
        out = drv.svc.store.outbox(case)
        n_expected = len(final.notices) + len(final.outcomes) + sum(1 for o in final.outcomes if o.retracted)
        check(len(out) == n_expected, f"outbox: {len(out)} messages, expected {n_expected}")
        def strip(rows):
            return [{k: v for k, v in r.items() if k != "id"} for r in rows]
        before = strip(drv.svc.store.stat_events())
        drv.svc.rebuild_statistics()
        after = strip(drv.svc.store.stat_events())
        check(before == after, f"statistics: {len(before)} events, rebuilt from the command log gives the same")
    if raw.get("save"):
        final.save(str(path.parent / raw["save"]))
    ok = sum(1 for c, _ in res.checks if c)
    emit(lab.msg("check.summary", ok=ok, n=len(res.checks)) + "\n")
    return res


def _check_stats(svc, spec: dict, check) -> None:
    """expect_stats: {query: kpis|current|daily|events|deadlines, args: {...}, client: ..., row: {...} (match),
    values: {...} (expected in the matching row), rows: N (number of rows), error: Type}"""
    query, args = spec["query"], dict(spec.get("args") or {})
    client = spec.get("client", "statistics-system")
    fn = {"kpis": svc.stats_kpis, "current": svc.stats_current, "daily": svc.stats_daily,
          "events": svc.stats_events, "deadlines": svc.stats_deadlines}[query]
    label = f"stats {query} {_spec(args)}" if args else f"stats {query}"
    if spec.get("error"):
        try:
            fn(client, **args)
            check(False, f"{label}: no error, expected {spec['error']}")
        except Exception as exc:      # noqa: BLE001
            check(type(exc).__name__ == spec["error"], f"{label}: error {type(exc).__name__}: {exc}")
        return
    res = fn(client, **args)
    rows = res["rows"]
    if "absent" in spec:
        import json
        text = json.dumps(res, ensure_ascii=False, default=str)
        check(spec["absent"] not in text, f"{label}: does not contain {spec['absent']!r}")
    if "rows" in spec:
        check(len(rows) == spec["rows"], f"{label}: {len(rows)} rows, expected {spec['rows']}")
    for key, want in (spec.get("meta") or {}).items():
        check(res["meta"].get(key) == want, f"{label}: meta {key} {res['meta'].get(key)!r}, expected {want!r}")
    if "values" in spec:
        match = spec.get("row") or {}
        hits = [r for r in rows if all(_get(r, k) == v for k, v in match.items())]
        if len(hits) != 1:
            check(False, f"{label}: {len(hits)} rows match {_spec(match)}, expected 1")
            return
        bad = {k: _get(hits[0], k) for k, v in spec["values"].items() if _get(hits[0], k) != v}
        check(not bad, f"{label}: {_spec(match)} → {_spec(spec['values'])}" + (f" — got {_spec(bad)}" if bad else ""))


def _get(row: dict, key: str):
    if key in row:
        return row[key]
    if key.startswith("data."):
        return (row.get("data") or {}).get(key[5:])
    if key.startswith("ref."):
        return (row.get("refs") or row.get("references") or {}).get(key[4:])
    return None


def _spec(spec: dict) -> str:
    return ", ".join(f"{k}={v}" for k, v in spec.items())


def _check(engine: Engine, case: str, spec: dict, check) -> None:
    ref = spec["deadline"]
    try:
        if spec.get("kind"):
            hits = [d for d in engine.deadlines.values()
                    if d.case_id == case and d.template_id == ref and d.kind.value == spec["kind"]]
            if not hits:
                raise KeyError(f"no time limit {ref} of kind {spec['kind']}")
            d = hits[spec.get("nr", -1)]
        else:
            d = engine.resolve(ref, case)
    except (KeyError, ValueError) as exc:
        check(False, str(exc))
        return
    problems = []
    if "end" in spec:
        want, got = spec["end"], _end(d.end_at)
        if not (want is None and got is None) and str(want) != str(got):
            problems.append(f"end {got}, expected {want}")
    if "status" in spec and d.status.value != spec["status"]:
        problems.append(f"status {d.status.value}, expected {spec['status']}")
    if "duration" in spec and str(d.duration) != str(spec["duration"]):
        problems.append(f"duration {d.duration}, expected {spec['duration']}")
    lvl = engine.level(d)
    lvl = lvl.value if lvl else "—"
    if "level" in spec and lvl != spec["level"]:
        problems.append(f"level {lvl}, expected {spec['level']}")
    flags = engine.flags(d)
    for text in _as_list(spec.get("explain")):
        if not any(text in st for st in d.steps):
            problems.append(f"steps do not contain {text!r}")
    if "target_end" in spec and str(_end(d.target_end)) != str(spec["target_end"]):
        problems.append(f"target_end {_end(d.target_end)}, expected {spec['target_end']}")
    if "flags" in spec and flags != spec["flags"]:
        problems.append(f"flags {flags}, expected {spec['flags']}")
    msg = f"{d.name}: end {_end(d.end_at) or '—'}, status {d.status.value}, level {lvl}, flags {flags}"
    check(not problems, msg if not problems else msg + " — " + "; ".join(problems))
