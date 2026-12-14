"""Parsing time limit templates (English YAML schema).

    - id: F-AMMR-46
      name: {sv: Överföring, en: Transfer}      # short name, or a plain string
      description: {sv: "...", en: "..."}       # optional longer text
      act: AMMR
      source: AMMR art. 46.1
      duration: [6, months]                      # null = no fixed length (indeterminate)
      start: [S-GODT, S-BEKR]
      rule: EU_PACT                              # calculation rule
      jurisdiction: SE                           # optional, default from settings
      consequence: {category: RESPONSIBILITY, text: "..."}
      stop: [E-ÖVERFÖRD]
      restart: [E-REVIEW]
      on_expiry: S-GODT                          # event created when the time limit passes
      on_warning: W-TRANSFER                     # event created when the warning is given
      warning: [7, days]                         # warning threshold
      target: [5, working_days]                  # internal target, not a legal time limit
      backward: false                            # counted backwards from the start
      references: {domain_start: RESPONSIBILITY, domain_end: RESPONSIBILITY}
      actions:
        - attributes: [AVVIK]
          type: EXTEND         # EXTEND SHORTEN FREEZE POSTPONE PROCEDURE_CHANGE CONSEQUENCE_SUSPENDED NO_EFFECT
          mode: REPLACE        # REPLACE ADD RESTART UNTIL_EVENT BY_AGREEMENT NONE
          duration: [3, years]
          cap: true            # the duration is a maximum ("at most")
          new_start: S-UNDERR
          until: H-KRISSLUT
          trigger: AUTHORITY   # DIRECT AUTHORITY COURT COUNCIL OTHER_STATE AGREEMENT
          requirement: "..."
          consequence: {category: CEASES, text: "..."}
          reverts: false
          excludes: [KRIS]
          input_required: false
          review_every: [4, months]   # creates a review time limit
          review_event: E-REVIEW       # event that restarts the review time limit
          target_template: F-APR-35-4
          source: AMMR 46.2
          unclear: "..."
"""
from __future__ import annotations

from .duration import Duration
from .model import ActionSpec, ActionType, Mode, Template, Trigger


def as_list(x) -> list:
    if x is None:
        return []
    return list(x) if isinstance(x, (list, tuple)) else [x]


def _duration(x):
    return Duration.of(x) if x not in (None, "") else None


def _consequence(raw) -> tuple[str | None, object]:
    if raw is None:
        return None, None
    if isinstance(raw, dict) and "category" in raw:
        return raw.get("category"), raw.get("text")
    return None, raw


def parse_action(raw: dict, own_starts: list[str], where: str = "") -> ActionSpec:
    known = {"attributes", "type", "mode", "duration", "cap", "new_start", "until", "trigger", "requirement",
             "consequence", "reverts", "excludes", "input_required", "review_every", "review_event",
             "target_template", "source", "unclear", "summary", "previous_row"}
    unknown = set(raw) - known
    if unknown:
        raise ValueError(f"{where}: unknown action keys {sorted(unknown)}")
    new_start = raw.get("new_start")
    if new_start in own_starts:
        new_start = None
    cat, text = _consequence(raw.get("consequence"))
    return ActionSpec(
        attributes=frozenset(as_list(raw["attributes"])),
        type=ActionType(raw["type"]),
        mode=Mode(raw.get("mode", "NONE")),
        duration=_duration(raw.get("duration")),
        cap=bool(raw.get("cap", False)),
        new_start=new_start,
        until=raw.get("until"),
        trigger=Trigger(raw.get("trigger", "DIRECT")),
        requirement=raw.get("requirement", "") or "",
        consequence_text=text,
        consequence_category=cat,
        reverts=bool(raw.get("reverts", False)),
        excludes=frozenset(as_list(raw.get("excludes"))),
        source=str(raw.get("source", "")),
        unclear=raw.get("unclear", "") or "",
        input_required=bool(raw.get("input_required", False)),
        review_every=_duration(raw.get("review_every")),
        review_event=raw.get("review_event"),
        target_template=raw.get("target_template"),
        summary=raw.get("summary", "") or "",
    )


TEMPLATE_KEYS = {"id", "name", "framework", "act", "source", "duration", "start", "rule", "jurisdiction",
                 "consequence", "stop", "restart", "on_expiry", "on_warning", "warning", "target", "backward",
                 "references", "actions", "note", "start_note", "variants", "description"}


def parse_template(raw: dict, framework: str, default_rule: str | None = None) -> Template:
    unknown = set(raw) - TEMPLATE_KEYS
    if unknown:
        raise ValueError(f"template {raw.get('id')}: unknown keys {sorted(unknown)}")
    starts = as_list(raw.get("start"))
    cat, text = _consequence(raw.get("consequence"))
    rule = raw.get("rule") or default_rule
    if not rule:
        raise ValueError(f"template {raw['id']}: no calculation rule")
    return Template(
        id=raw["id"], name=raw.get("name", raw["id"]), framework=raw.get("framework", framework),
        act=str(raw.get("act", "")), source=str(raw.get("source", "")),
        duration=_duration(raw.get("duration")), start_codes=starts, rule=rule,
        category=cat or "NONE_STATED", consequence=text or "",
        actions=[parse_action(a, starts, f"template {raw['id']}") for a in raw.get("actions", []) or []],
        stop_events=as_list(raw.get("stop")), restart_events=as_list(raw.get("restart")),
        on_expiry=raw.get("on_expiry"), on_warning=raw.get("on_warning"),
        target=_duration(raw.get("target")), backward=bool(raw.get("backward", False)),
        warning=_duration(raw.get("warning")), references=dict(raw.get("references") or {}),
        jurisdiction=raw.get("jurisdiction"), note=raw.get("note", "") or "",
        start_note=raw.get("start_note", "") or "", variants=raw.get("variants", "") or "",
        description=raw.get("description", "") or "")
