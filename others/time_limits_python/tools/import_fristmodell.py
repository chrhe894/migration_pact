"""Builds config/frameworks/eu-pact/time_limits.yaml from the documentation.

Sources:
    docs/shared/time-limits/data/fristmodell.yaml     time limits and actions (Swedish keys)
    config/frameworks/eu-pact/overrides.yaml          what the service needs in addition

Run from time_limits_app/:

    python tools/import_fristmodell.py            write the file
    python tools/import_fristmodell.py --check    exit 1 if the file is out of date

The model in the documentation stays the source. Do not edit time_limits.yaml by hand.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import yaml

CODE = Path(__file__).resolve().parent.parent
APP = Path(os.environ.get("TIME_LIMITS_APP_DIR") or CODE.parents[1] / "time_limits_app")
MODEL = APP.parent / "docs" / "shared" / "time-limits" / "data" / "fristmodell.yaml"
OVERRIDES = APP / "config" / "frameworks" / "eu-pact" / "overrides.yaml"
OUT = APP / "config" / "frameworks" / "eu-pact" / "time_limits.yaml"

UNITS = {"timmar": "hours", "dagar": "days", "arbetsdagar": "working_days", "veckor": "weeks",
         "månader": "months", "år": "years"}
TYPES = {"FÖRLÄNGNING": "EXTEND", "FÖRKORTNING": "SHORTEN", "FRYSNING": "FREEZE",
         "UPPSKJUTANDE": "POSTPONE", "FÖRFARANDEBYTE": "PROCEDURE_CHANGE",
         "FÖLJD_UTEBLIR": "CONSEQUENCE_SUSPENDED", "INGEN_PÅVERKAN": "NO_EFFECT"}
MODES = {"ERSÄTT": "REPLACE", "TILLÄGG": "ADD", "SAMMA": "RESTART", "TILL_HÄNDELSE": "UNTIL_EVENT",
         "ENLIGT_AVTAL": "BY_AGREEMENT", "INGEN": "NONE"}
TRIGGERS = {"DIREKT": "DIRECT", "MYNDIGHET": "AUTHORITY", "DOMSTOL": "COURT", "RÅDSBESLUT": "COUNCIL",
            "ANNAN_STAT": "OTHER_STATE", "AVTAL": "AGREEMENT"}
ATTRIBUTE_KINDS = {"Ärende": "CASE", "Läge": "SITUATION", "EU-beslut": "EU_DECISION"}
TEMPLATE_KEYS = {"id", "namn", "akt", "källa", "process", "längd", "start", "följd", "åtgärder", "startnot",
                 "varianter", "tidsangivelse"}
ACTION_KEYS = {"attribut", "typ", "sätt", "längd", "högst", "ny_start", "till", "utlöses", "krav", "följd",
               "återgång", "utesluter", "källa", "oklart", "d", "tidigare"}
OVERRIDE_TEMPLATE_KEYS = {"category", "stop", "on_expiry", "on_warning", "warning", "rule", "restart", "target"}
OVERRIDE_ACTION_KEYS = {"consequence_category", "mode", "input_required", "review_every", "review_event",
                        "target_template", "cap", "duration"}


def sv(text):
    return {"sv": text} if text not in (None, "") else None


def duration(x):
    if x in (None, ""):
        return None
    value, unit = x
    return [int(value), UNITS.get(unit, unit)]


def action_key(tid: str, attrs) -> str:
    return f"{tid}:{'+'.join(sorted(attrs))}"


def _put(d: dict, key: str, value):
    if value not in (None, "", [], {}, False):
        d[key] = value


def convert_action(tid: str, raw: dict, over: dict, errors: list) -> dict:
    unknown = set(raw) - ACTION_KEYS
    if unknown:
        errors.append(f"{action_key(tid, raw['attribut'])}: unknown keys {sorted(unknown)}")
    bad = set(over) - OVERRIDE_ACTION_KEYS
    if bad:
        errors.append(f"overrides {action_key(tid, raw['attribut'])}: unknown keys {sorted(bad)}")
    a: dict = {"attributes": list(raw["attribut"]), "type": TYPES[raw["typ"]],
               "mode": over.get("mode") or MODES[raw["sätt"]]}
    _put(a, "duration", over.get("duration") or duration(raw.get("längd")))
    _put(a, "cap", bool(over.get("cap", raw.get("högst", False))))
    _put(a, "new_start", raw.get("ny_start"))
    _put(a, "until", raw.get("till"))
    a["trigger"] = TRIGGERS[raw.get("utlöses", "DIREKT")]
    _put(a, "requirement", sv(raw.get("krav")))
    if raw.get("följd"):
        cat = over.get("consequence_category")
        if not cat:
            errors.append(f"{action_key(tid, raw['attribut'])} has its own consequence but no "
                          "consequence_category in overrides.yaml")
        a["consequence"] = {"category": cat, "text": sv(raw["följd"])}
    elif over.get("consequence_category"):
        a["consequence"] = {"category": over["consequence_category"]}
    _put(a, "reverts", bool(raw.get("återgång", False)))
    _put(a, "excludes", list(raw.get("utesluter") or []))
    _put(a, "input_required", bool(over.get("input_required", False)))
    _put(a, "review_every", over.get("review_every"))
    _put(a, "review_event", over.get("review_event"))
    _put(a, "target_template", over.get("target_template"))
    _put(a, "source", str(raw.get("källa", "")))
    _put(a, "unclear", sv(raw.get("oklart")))
    _put(a, "summary", sv(raw.get("d")))
    _put(a, "previous_row", str(raw["tidigare"]) if raw.get("tidigare") is not None else None)
    return a


def build() -> tuple[dict, list[str]]:
    model = yaml.safe_load(MODEL.read_text(encoding="utf-8"))
    over = yaml.safe_load(OVERRIDES.read_text(encoding="utf-8"))
    errors: list[str] = []
    rule_by_act = over.get("rule_by_act") or {}
    domains = over.get("domains") or {}
    t_over = over.get("templates") or {}
    a_over = {action_key(k.split(":", 1)[0], k.split(":", 1)[1].split("+")): v
              for k, v in (over.get("actions") or {}).items()}
    used_actions: set[str] = set()
    templates = []
    for raw in model["frister"]:
        tid = raw["id"]
        unknown = set(raw) - TEMPLATE_KEYS
        if unknown:
            errors.append(f"{tid}: unknown keys {sorted(unknown)}")
        o = dict(t_over.get(tid) or {})
        bad = set(o) - OVERRIDE_TEMPLATE_KEYS
        if bad:
            errors.append(f"overrides {tid}: unknown keys {sorted(bad)}")
        if "category" not in o:
            errors.append(f"{tid}: no category in overrides.yaml")
        act = str(raw.get("akt", ""))
        rule = o.get("rule") or rule_by_act.get(act)
        if not rule:
            errors.append(f"{tid}: no rule for act {act!r}")
        t: dict = {"id": tid, "name": sv(raw.get("namn", tid)), "act": act, "source": str(raw.get("källa", "")),
                   "duration": duration(raw.get("längd"))}
        starts = raw.get("start")
        t["start"] = list(starts) if isinstance(starts, list) else [starts]
        t["rule"] = rule
        t["consequence"] = {"category": o.get("category")}
        _put(t["consequence"], "text", sv(raw.get("följd")))
        for key in ("stop", "restart", "on_expiry", "on_warning", "warning", "target"):
            _put(t, key, o.get(key))
        proc = raw.get("process") or []
        refs = {}
        for key, name in zip(("domain_start", "domain_end"), proc):
            if name not in domains:
                errors.append(f"{tid}: process {name!r} has no domain in overrides.yaml")
            refs[key] = domains.get(name, name)
        _put(t, "references", refs)
        _put(t, "start_note", sv(raw.get("startnot")))
        _put(t, "variants", sv(raw.get("varianter")))
        _put(t, "note", sv(raw.get("tidsangivelse")))
        actions = []
        for a in raw.get("åtgärder") or []:
            key = action_key(tid, a["attribut"])
            used_actions.add(key)
            actions.append(convert_action(tid, a, a_over.get(key) or {}, errors))
        _put(t, "actions", actions)
        templates.append(t)
    ids = {t["id"] for t in templates}
    for tid in set(t_over) - ids:
        errors.append(f"overrides.yaml names an unknown template: {tid}")
    for key in set(a_over) - used_actions:
        errors.append(f"overrides.yaml: the action {key} is not in the model")

    attributes = {}
    for code, a in (model.get("attribut") or {}).items():
        entry = {"name": sv(a.get("namn")), "description": sv(a.get("beskrivning")),
                 "kind": ATTRIBUTE_KINDS.get(a.get("slag"), a.get("slag"))}
        _put(entry, "scope", sv(a.get("omfattning")))
        attributes[code] = entry
    events = {code: sv(text) for code, text in (model.get("händelser") or {}).items()}
    for code, text in (over.get("events") or {}).items():
        events[code] = text
    out = {
        "framework": over["framework"],
        "name": over.get("name"),
        "calculation_rules": over.get("calculation_rules") or {},
        "codes": {
            "start_points": {code: sv(text) for code, text in (model.get("startpunkter") or {}).items()},
            "events": events,
            "attributes": attributes,
        },
        "templates": templates,
    }
    return out, errors


HEADER = """\
# GENERATED FILE. Do not edit by hand.
# Source: docs/shared/time-limits/data/fristmodell.yaml and overrides.yaml in this folder.
# Rebuild: python tools/import_fristmodell.py
"""


class _Dumper(yaml.SafeDumper):
    pass


def _represent_list(dumper, value):
    flow = all(isinstance(v, (str, int, float, bool)) for v in value)
    return dumper.represent_sequence("tag:yaml.org,2002:seq", value, flow_style=flow)


def _represent_dict(dumper, value):
    flow = len(value) <= 2 and all(isinstance(v, str) and len(v) < 40 for v in value.values())
    return dumper.represent_mapping("tag:yaml.org,2002:map", value.items(), flow_style=flow)


_Dumper.add_representer(list, _represent_list)
_Dumper.add_representer(dict, _represent_dict)


def render(data: dict) -> str:
    return HEADER + yaml.dump(data, Dumper=_Dumper, allow_unicode=True, sort_keys=False, width=110)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--check", action="store_true", help="exit 1 if the file is out of date")
    a = p.parse_args(argv)
    data, errors = build()
    if errors:
        for e in errors:
            print("ERROR", e, file=sys.stderr)
        return 1
    text = render(data)
    if a.check:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != text:
            print(f"{OUT.relative_to(APP)} is out of date. Run python tools/import_fristmodell.py", file=sys.stderr)
            return 1
        print("up to date")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"{OUT.relative_to(APP)}: {len(data['templates'])} templates, "
          f"{sum(len(t.get('actions', [])) for t in data['templates'])} actions, "
          f"{len(data['codes']['attributes'])} attributes, {len(data['codes']['events'])} events")
    return 0


if __name__ == "__main__":
    sys.exit(main())
