"""Command line: python -m time_limits <command>.

Commands:
    calc START DURATION [--rule RULE] [--jurisdiction ID] [--backward]      compute the end of a time limit
    holidays YEAR [--jurisdiction SE] [--kinds public,eve]                  list holidays
    templates [--act AMMR] [--framework eu-pact]                            list templates
    template ID                                                             show a template and its actions
    config                                                                  check the configuration
    run SCENARIO.yaml ... [--quiet] [--service]                             run scenarios and check the results
    demo [--quiet] [--service]                                              run every example in examples/

Common options: --config PATH (settings.yaml), --lang sv|en.
"""
from __future__ import annotations

import argparse
import sys

from .commands import parse_time
from .config import APP_ROOT, ConfigError, load_config
from .duration import Duration
from .rules import compute_end
from .scenario import run_file


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    p = argparse.ArgumentParser(prog="time_limits", description="General time limit engine")
    p.add_argument("--config", help="path to settings.yaml")
    p.add_argument("--lang", help="language of the output")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("calc", help="compute the end of a time limit")
    c.add_argument("start")
    c.add_argument("duration", help='for example "3 days", "72h", "6 months"')
    c.add_argument("--rule", help="calculation rule (default: adhoc_rule in settings.yaml)")
    c.add_argument("--jurisdiction")
    c.add_argument("--backward", action="store_true")
    h = sub.add_parser("holidays")
    h.add_argument("year", type=int)
    h.add_argument("--jurisdiction")
    h.add_argument("--kinds", default="public", help="comma separated, for example public,eve")
    m = sub.add_parser("templates")
    m.add_argument("--act")
    m.add_argument("--framework")
    one = sub.add_parser("template")
    one.add_argument("id")
    sub.add_parser("config")
    for name in ("run", "demo"):
        r = sub.add_parser(name)
        if name == "run":
            r.add_argument("files", nargs="+")
        r.add_argument("--quiet", action="store_true")
        r.add_argument("--service", action="store_true", help="run through the service and SQLite (in memory)")
    t = sub.add_parser("test", help="run the test cases in tests/ and examples/ in their modes")
    t.add_argument("--quiet", action="store_true")
    t.add_argument("--only", help="run only test cases whose id matches this pattern, for example TC-BER-*")
    sd = sub.add_parser("service-demo", help="show the service: authorization, idempotency, tick and outbox")
    sd.add_argument("--db", default=":memory:", help="SQLite file (default: in memory)")
    a = p.parse_args(argv)

    try:
        cfg = load_config(a.config)
    except ConfigError as exc:
        print(exc, file=sys.stderr)
        return 2
    lab = cfg.label(a.lang)

    if a.cmd == "calc":
        rule = cfg.resolve_rule(a.rule or cfg.adhoc_rule, a.jurisdiction)
        cal = cfg.calendar(a.jurisdiction, lab.language)
        res = compute_end(parse_time(a.start), Duration.of(a.duration), rule, cal, a.backward, lab)
        print(f"{rule.code}: {lab.text(rule.name)} ({rule.source})" + ("" if rule.verified else " — not verified"))
        for s in res.steps:
            print("  " + s)
        print(f"{lab.msg('report.end')}: {res.end:%Y-%m-%d %H:%M:%S}")
        return 0
    if a.cmd == "holidays":
        cal = cfg.calendar(a.jurisdiction, lab.language)
        for d, n in cal.holidays(a.year, a.kinds.split(",")).items():
            print(f"{d}  {lab.weekday(d):<9} {n}")
        return 0
    if a.cmd == "templates":
        for t in cfg.templates.values():
            if (a.act and t.act != a.act) or (a.framework and t.framework != a.framework):
                continue
            print(f"{t.id:<15} {t.framework:<18} {lab.fmt(t.duration):<15} {','.join(t.start_codes):<18} "
                  f"{lab.text(t.name)}")
        return 0
    if a.cmd == "template":
        t = cfg.templates.get(a.id)
        if t is None:
            print(f"unknown template: {a.id}", file=sys.stderr)
            return 1
        print(f"{t.id}: {lab.text(t.name)} ({t.source})")
        print(f"  {lab.fmt(t.duration)} — {' | '.join(t.start_codes) or '—'} — {t.rule} — {t.framework}")
        label, text = lab.category(t.category), lab.text(t.consequence)
        print(f"  {text}" if text.startswith(label) else f"  {label}" + (f". {text}" if text else ""))
        for key, value in (("note", t.note), ("start", t.start_note)):
            if lab.text(value):
                print(f"  {key}: {lab.text(value)}")
        if t.target:
            print(f"  target: {lab.fmt(t.target)}")
        for key, vals in (("stop", t.stop_events), ("restart", t.restart_events)):
            if vals:
                print(f"  {key}: {', '.join(vals)}")
        if t.on_expiry:
            print(f"  on_expiry: {t.on_expiry}")
        if t.references:
            print("  references: " + ", ".join(f"{k}={v}" for k, v in t.references.items()))
        for x in t.actions:
            dur = ("≤ " if x.cap else "") + (lab.fmt(x.duration) if x.duration else "")
            print(f"  - {x.label():<22} {x.type.value:<22} {x.mode.value:<12} {dur:<16} "
                  f"{x.new_start or '':<10} {x.source}")
            for key, value in (("requirement", x.requirement), ("unclear", x.unclear)):
                if lab.text(value):
                    print(f"      {key}: {lab.text(value)}")
        return 0
    if a.cmd == "config":
        print(f"config {cfg.config_version}: {len(cfg.jurisdictions)} jurisdictions, {len(cfg.rules)} rules, "
              f"{len(cfg.templates)} templates, {len(cfg.processes)} processes, {len(cfg.clients)} clients, "
              f"languages {', '.join(cfg.labels)}")
        for n in cfg.notes:
            print("  note:", n)
        return 0
    if a.cmd == "test":
        return _test(cfg, a.quiet, a.only)
    if a.cmd == "service-demo":
        return _service_demo(cfg, a.db, a.lang)
    if a.cmd in ("run", "demo"):
        files = a.files if a.cmd == "run" else sorted((APP_ROOT / "examples").glob("*.yaml"))
        mode = "service" if a.service else "direct"
        results = [run_file(f, verbose=not a.quiet, mode=mode, config=cfg) for f in files]
        for r in results:
            print(f"{'OK  ' if r.ok else 'FAIL'}  {r.name}")
        return 0 if all(r.ok for r in results) else 1
    return 2


def _test(cfg, quiet: bool, only: str | None) -> int:
    """Runs every test case (tests/*.yaml) and example (examples/*.yaml) in the modes it declares."""
    import fnmatch

    import yaml

    from .scenario import modes_of
    files = [f for f in sorted((APP_ROOT / "tests").glob("*.yaml")) if f.name != "coverage.yaml"]
    files += sorted((APP_ROOT / "examples").glob("*.yaml"))
    rows = []
    for f in files:
        raw = yaml.safe_load(f.read_text(encoding="utf-8"))
        tid = raw.get("id", f.stem)
        if only and not fnmatch.fnmatchcase(tid, only):
            continue
        for mode in modes_of(raw):
            r = run_file(f, verbose=not quiet, mode=mode, config=cfg)
            ok = sum(1 for c, _ in r.checks if c)
            rows.append((tid, mode, r.ok, ok, len(r.checks), raw.get("name", "")))
    for tid, mode, passed, ok, n, name in rows:
        print(f"{'OK  ' if passed else 'FAIL'}  {tid:<10} {mode:<8} {ok:>3}/{n:<3} {name}")
    failed = [r for r in rows if not r[2]]
    print(f"{len(rows) - len(failed)} of {len(rows)} runs pass, "
          f"{sum(r[3] for r in rows)} of {sum(r[4] for r in rows)} checks")
    return 1 if failed else 0


def _service_demo(cfg, db: str, lang: str | None) -> int:
    """A short walk through the service. Returns 1 if something behaves unexpectedly."""
    from .engine import InvalidRequest
    from .service import Conflict, NotAllowed, Service
    from .store import SqliteStore

    clock = {"now": parse_time("2027-03-01 09:00")}
    svc = Service(SqliteStore(db), cfg, clock=lambda: clock["now"], language=lang)
    problems = []

    def show(title, value):
        print(f"{title}: {value}")

    svc.subscribe("mv-case-system", "https://example.invalid/hooks/time-limits", case_pattern="A-*")
    r = svc.execute("mv-case-system", "A-1", {"type": "create", "template": "F-AMMR-46", "start_code": "S-GODT"},
                    idempotency_key="A-1:create")
    show("create", r["deadline"])
    again = svc.execute("mv-case-system", "A-1", {"type": "create", "template": "F-AMMR-46", "start_code": "S-GODT"},
                        idempotency_key="A-1:create")
    show("same key again", f"replayed={again.get('replayed')}, seq={again['seq']}")
    if not again.get("replayed") or again["seq"] != r["seq"]:
        problems.append("idempotency")
    try:
        svc.execute("mv-case-system", "A-1", {"type": "event", "code": "E-ÖVERFÖRD"}, idempotency_key="A-1:create")
        problems.append("conflict not detected")
    except Conflict as exc:
        show("same key, other request", exc)
    try:
        svc.execute("police", "A-1", {"type": "create", "template": "F-AMMR-46"})
        problems.append("authorization")
    except NotAllowed as exc:
        show("police creates F-AMMR-46", exc)
    try:
        svc.execute("mv-case-system", "A-1", {"type": "create", "template": "F-AMMR-46",
                                              "references": {"domain_start": "MOON"}})
        problems.append("reference validation")
    except InvalidRequest as exc:
        show("invalid reference", exc)
    for at in ("2027-08-26 10:00", "2027-09-02 00:00"):
        clock["now"] = parse_time(at)
        show(f"tick {at}", svc.tick())
    sent = []
    show("dispatch", svc.dispatch(lambda sub, msg: sent.append((sub["target"], msg["kind"], msg["payload"]["text"]))))
    for target, kind, text in sent:
        print(f"  -> {target} [{kind}] {text}")
    if [k for _, k, _ in sent] != ["warning", "outcome"]:
        problems.append(f"outbox: {[k for _, k, _ in sent]}")
    case = svc.get_case("A-1", language=lang)
    d = case["deadlines"][0]
    show("case A-1", f"{d['template']} {d['status']} end {d['end']}, config {case['case']['config_version']}")
    svc.link_external("mv-case-system", "MV-4711", "A-1")
    linked = svc.resolve_external("mv-case-system", "MV-4711")
    show("external id MV-4711 -> " + str(linked), "")
    if linked != "A-1":
        problems.append("external id")
    found = svc.find(references={"domain_end": "RESPONSIBILITY"})
    show("find domain_end=RESPONSIBILITY", [x["id"] for x in found])
    print("OK" if not problems else "FAIL: " + ", ".join(problems))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
