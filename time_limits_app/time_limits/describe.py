"""Descriptions for a user interface: every id together with its display text.

describe_template() gives one template with its action menu. catalog() gives everything a user
interface needs to show and build time limits: templates, codes, reference types with their
catalogs, units, calculation rules, consequence categories and the labels of the enums.

An id without a text has label None. The user interface shows the id and marks it as unknown.
"""
from __future__ import annotations

from .duration import Unit
from .i18n import jsonable
from .model import ActionType, Flag, Kind, Level, Mode, Status, Trigger

ENUMS = {"status": Status, "level": Level, "flag": Flag, "kind": Kind, "action_type": ActionType, "mode": Mode,
         "trigger": Trigger}


def _code(cfg, code, lang):
    if not code:
        return None
    return {"id": code, "label": cfg.code_text(code, lang) or None}


def _dur(lab, d):
    return None if d is None else {"value": d.value, "unit": d.unit.value, "text": lab.duration(d)}


def describe_action(cfg, lab, a) -> dict:
    lang = lab.language
    return {
        "attributes": [_code(cfg, c, lang) for c in sorted(a.attributes)],
        "type": {"id": a.type.value, "label": lab.enum("action_type", a.type)},
        "mode": {"id": a.mode.value, "label": lab.enum("mode", a.mode)},
        "duration": _dur(lab, a.duration),
        "cap": a.cap,
        "new_start": _code(cfg, a.new_start, lang),
        "until": _code(cfg, a.until, lang),
        "trigger": {"id": a.trigger.value, "label": lab.enum("trigger", a.trigger)},
        "requirement": lab.text(a.requirement),
        "unclear": lab.text(a.unclear),
        "summary": lab.text(a.summary),
        "consequence": ({"category": a.consequence_category, "label": lab.category(a.consequence_category),
                         "text": lab.text(a.consequence_text)} if a.consequence_category or a.consequence_text else None),
        "reverts": a.reverts,
        "excludes": [_code(cfg, c, lang) for c in sorted(a.excludes)],
        "input_required": a.input_required,
        "review_every": _dur(lab, a.review_every),
        "target_template": a.target_template,
        "source": a.source,
    }


def describe_template(cfg, lab, t, origin: str = "config", status: str = "published") -> dict:
    lang = lab.language
    rule = None
    try:
        r = cfg.resolve_rule(t.rule, t.jurisdiction)
        rule = {"id": t.rule, "resolved": r.code, "label": lab.text(r.name), "verified": r.verified}
    except Exception:       # noqa: BLE001 - an unknown rule is shown, not raised
        rule = {"id": t.rule, "resolved": None, "label": None, "verified": False}
    refs = []
    for key, value in t.references.items():
        spec = cfg.reference_types.get(key) or {}
        refs.append({"type": key, "type_label": lab.text(spec.get("label"), key), "value": value,
                     "label": cfg.reference_label(key, value, lang)})
    return {
        "id": t.id, "version": t.version, "origin": origin, "status": status,
        "name": lab.text(t.name, t.id), "description": lab.text(t.description),
        "framework": t.framework, "act": t.act, "source": t.source,
        "duration": _dur(lab, t.duration), "no_fixed_length": lab.text(t.note) if t.duration is None else "",
        "start": [_code(cfg, c, lang) for c in t.start_codes],
        "start_note": lab.text(t.start_note),
        "stop": [_code(cfg, c, lang) for c in t.stop_events],
        "restart": [_code(cfg, c, lang) for c in t.restart_events],
        "on_expiry": _code(cfg, t.on_expiry, lang), "on_warning": _code(cfg, t.on_warning, lang),
        "rule": rule, "jurisdiction": t.jurisdiction or cfg.default_jurisdiction,
        "consequence": {"category": t.category, "label": lab.category(t.category), "text": lab.text(t.consequence)},
        "warning": _dur(lab, t.warning), "target": _dur(lab, t.target), "backward": t.backward,
        "references": refs,
        "actions": [describe_action(cfg, lab, a) for a in t.actions],
    }


def catalog(cfg, lab, templates: list[dict]) -> dict:
    lang = lab.language
    attrs = []
    for code, a in sorted(cfg.codes.get("attributes", {}).items()):
        attrs.append({"id": code, "label": lab.text(a.get("name"), code), "description": lab.text(a.get("description")),
                      "kind": a.get("kind"), "scope": lab.text(a.get("scope"))})
    refs = []
    for key, spec in cfg.reference_types.items():
        item = {"type": key, "label": lab.text(spec.get("label"), key), "required": bool(spec.get("required"))}
        if spec.get("catalog"):
            item.update(catalog=spec["catalog"], strict=spec.get("strict", True),
                        entries=cfg.catalog_entries(spec["catalog"], lang))
        else:
            item["values"] = spec.get("values", "any")
        refs.append(item)
    return jsonable({
        "config_version": cfg.config_version,
        "language": lang,
        "templates": templates,
        "codes": {
            "start_points": [{"id": c, "label": lab.text(v, c)} for c, v in sorted(cfg.codes["start_points"].items())],
            "events": [{"id": c, "label": lab.text(v, c)} for c, v in sorted(cfg.codes["events"].items())],
            "attributes": attrs,
        },
        "reference_types": refs,
        "units": [{"id": u.value, "label": (lab.data.get("units") or {}).get(u.value, [u.value, u.value])[1]}
                  for u in Unit],
        "rules": [{"id": r.code, "label": lab.text(r.name), "source": r.source, "verified": r.verified}
                  for r in cfg.rules.values()],
        "categories": [{"id": c.code, "label": lab.text(c.label), "keeps_open": c.keeps_open, "hard_limit": c.hard_limit}
                       for c in cfg.categories.values()],
        "enums": {group: [{"id": m.value, "label": lab.enum(group, m)} for m in enum] for group, enum in ENUMS.items()},
    })
