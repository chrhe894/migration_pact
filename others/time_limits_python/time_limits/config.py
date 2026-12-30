"""Loads and validates the configuration (config/settings.yaml and the files it names).

Everything that differs between countries, legal frameworks and client systems is configuration:

    settings.yaml                     version, defaults, file lists, warning thresholds
    jurisdictions/*.yaml              calendar (weekend, holidays), time zone, national calculation rules
    frameworks/*/time_limits.yaml     calculation rules, codes and time limit templates of a legal framework
    processes/*.yaml                  event-driven processes with own templates and counters
    reference_types.yaml              identities a time limit can be linked to (process, flow, activity …)
    catalogs.yaml                     the allowed ids of the reference types, with display texts
    consequence_categories.yaml       what happens when a time limit passes
    clients.yaml                      client systems and what they may do
    labels/*.yaml                     display texts and messages per language

The configuration version (settings version + a hash of all files) is stored with every case.
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .calendar import Calendar
from .duration import Duration, parse_unit
from .i18n import Labels
from .model import Category, Template
from .rules import CalcRule
from .templates import as_list, parse_template

CODE_ROOT = Path(__file__).resolve().parent.parent
# Configuration, test cases and examples live in time_limits_app/. Set TIME_LIMITS_APP_DIR to use another folder.
APP_ROOT = Path(os.environ.get("TIME_LIMITS_APP_DIR") or CODE_ROOT.parents[1] / "time_limits_app")
DEFAULT_CONFIG = APP_ROOT / "config" / "settings.yaml"
NATIONAL = "NATIONAL"


class ConfigError(ValueError):
    pass


@dataclass
class Config:
    root: Path
    version: str
    digest: str
    default_jurisdiction: str
    default_language: str
    languages: list[str]
    jurisdictions: dict[str, dict]
    national_rules: dict[str, str]
    rules: dict[str, CalcRule]
    categories: dict[str, Category]
    reference_types: dict[str, dict]
    catalogs: dict[str, dict]
    labels: dict[str, Labels]
    clients: dict[str, dict]
    warning_default: Duration | None
    warning_by_unit: dict
    templates: dict[str, Template]
    codes: dict[str, dict]
    processes: list = field(default_factory=list)
    adhoc_rule: str = NATIONAL
    statistics: dict = field(default_factory=dict)
    frameworks: dict[str, object] = field(default_factory=dict)
    files: list[Path] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)       # non-fatal findings, see check()

    @property
    def config_version(self) -> str:
        return f"{self.version}+{self.digest}"

    @property
    def stats_salt(self) -> str:
        """The secret salt for pseudonyms, from the environment variable in settings (statistics.salt_env)."""
        return os.environ.get(self.statistics.get("salt_env") or "", "") or "development-only-salt"

    # ------------------------------------------------------------------
    def calendar(self, jurisdiction: str | None = None, language: str | None = None) -> Calendar:
        """A new calendar for a jurisdiction (callers may add holidays to their own copy)."""
        jid = jurisdiction or self.default_jurisdiction
        if jid not in self.jurisdictions:
            raise ConfigError(f"unknown jurisdiction: {jid}")
        return Calendar(self.jurisdictions[jid], language or self.default_language)

    def label(self, language: str | None = None) -> Labels:
        lang = language or self.default_language
        if lang not in self.labels:
            raise ConfigError(f"no labels for language {lang!r}. Available: {', '.join(self.labels)}")
        return self.labels[lang]

    def resolve_rule(self, code: str, jurisdiction: str | None = None) -> CalcRule:
        """A calculation rule. NATIONAL is the rule of the jurisdiction."""
        if code == NATIONAL:
            jid = jurisdiction or self.default_jurisdiction
            code = self.national_rules.get(jid)
            if not code:
                raise ConfigError(f"jurisdiction {jid} has no national_rule")
        if code not in self.rules:
            raise ConfigError(f"unknown calculation rule: {code}")
        return self.rules[code]

    def check_references(self, refs: dict, where: str = "") -> list[str]:
        errors = []
        for key, value in (refs or {}).items():
            spec = self.reference_types.get(key)
            if spec is None:
                errors.append(f"{where}: unknown reference type {key!r}")
                continue
            if spec.get("catalog"):
                entries = self.catalogs[spec["catalog"]]["entries"]
                if spec.get("strict", True) and value not in entries:
                    errors.append(f"{where}: {key}={value!r} is not in the catalog {spec['catalog']} "
                                  f"({', '.join(entries) or 'empty'})")
                continue
            allowed = spec.get("values", "any")
            if allowed != "any" and value not in allowed:
                errors.append(f"{where}: {key}={value!r} is not one of {allowed}")
        for key, spec in self.reference_types.items():
            if spec.get("required") and key not in (refs or {}):
                errors.append(f"{where}: the reference {key} is required")
        return errors

    def reference_label(self, key: str, value, language: str | None = None) -> str | None:
        """The display text of a reference value. None when the id is not in the catalog (unknown id)."""
        spec = self.reference_types.get(key) or {}
        if not spec.get("catalog"):
            return None
        entry = self.catalogs[spec["catalog"]]["entries"].get(value)
        return self.label(language).text(entry.get("label"), str(value)) if entry else None

    def catalog_entries(self, name: str, language: str | None = None) -> list[dict]:
        lab = self.label(language)
        out = []
        for eid, e in self.catalogs[name]["entries"].items():
            out.append({"id": eid, "label": lab.text(e.get("label"), eid), "description": lab.text(e.get("description")),
                        "parent": e.get("parent"), "retired": bool(e.get("retired"))})
        return out

    def check_template(self, t: Template, known_templates=None) -> tuple[list[str], list[str]]:
        """Errors and notes for one template, against this configuration."""
        errors: list[str] = []
        notes: list[str] = []
        where = f"template {t.id}"
        known_templates = self.templates if known_templates is None else known_templates
        known_codes = set(self.codes["events"]) | set(self.codes["start_points"])
        jid = t.jurisdiction or self.default_jurisdiction
        if jid not in self.jurisdictions:
            errors.append(f"{where}: unknown jurisdiction {jid}")
        if t.rule == NATIONAL:
            if jid not in self.national_rules:
                errors.append(f"{where}: rule NATIONAL but jurisdiction {jid} has no national_rule")
        elif t.rule not in self.rules:
            errors.append(f"{where}: unknown calculation rule {t.rule}")
        if t.category not in self.categories:
            errors.append(f"{where}: unknown consequence category {t.category}")
        errors += self.check_references(t.references, where)
        for key, value in t.references.items():
            spec = self.reference_types.get(key) or {}
            if spec.get("catalog") and not spec.get("strict", True) and self.reference_label(key, value) is None:
                notes.append(f"{where}: {key}={value!r} is not in the catalog {spec['catalog']}")
        for a in t.actions:
            aw = f"{where} action {a.label()}"
            if a.consequence_category and a.consequence_category not in self.categories:
                errors.append(f"{aw}: unknown consequence category {a.consequence_category}")
            if a.target_template and a.target_template not in known_templates:
                errors.append(f"{aw}: unknown target_template {a.target_template}")
            for code in a.attributes | a.excludes:
                if code not in self.codes["attributes"]:
                    notes.append(f"{aw}: attribute {code} has no description in codes.attributes")
            for code in [c for c in (a.new_start, a.until, a.review_event) if c]:
                if code not in known_codes:
                    notes.append(f"{aw}: code {code} has no description in codes")
        for code in t.start_codes + t.stop_events + t.restart_events + [c for c in (t.on_expiry, t.on_warning) if c]:
            if code not in known_codes:
                notes.append(f"{where}: code {code} has no description in codes")
        return errors, notes

    def code_text(self, code: str, language: str | None = None) -> str:
        lab = self.label(language)
        for group in ("events", "start_points"):
            if code in self.codes.get(group, {}):
                return lab.text(self.codes[group][code])
        a = self.codes.get("attributes", {}).get(code)
        if a:
            return lab.text(a.get("name"))
        return ""


# ---------------------------------------------------------------------- loading
def _read(path: Path, files: list[Path]) -> dict:
    if not path.exists():
        raise ConfigError(f"configuration file not found: {path}")
    files.append(path)
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def load_config(path: str | Path | None = None) -> Config:
    settings_path = Path(path) if path else DEFAULT_CONFIG
    root = settings_path.parent
    files: list[Path] = []
    s = _read(settings_path, files)
    notes: list[str] = []

    jurisdictions: dict[str, dict] = {}
    national: dict[str, str] = {}
    rules: dict[str, CalcRule] = {}
    for rel in as_list(s.get("jurisdictions")):
        j = _read(root / rel, files)
        jid = j["id"]
        jurisdictions[jid] = j
        for code, raw in (j.get("calculation_rules") or {}).items():
            if code in rules:
                raise ConfigError(f"calculation rule {code} is defined twice")
            rules[code] = CalcRule.from_config(code, raw)
        if j.get("national_rule"):
            national[jid] = j["national_rule"]
    default_jid = s.get("default_jurisdiction") or next(iter(jurisdictions), None)
    if default_jid not in jurisdictions:
        raise ConfigError(f"default_jurisdiction {default_jid!r} is not loaded")

    cats_raw = _read(root / s["consequence_categories"], files).get("categories") or {}
    categories = {code: Category(code, bool(c.get("keeps_open", False)), bool(c.get("hard_limit", False)),
                                 c.get("label", code)) for code, c in cats_raw.items()}

    refs_raw = _read(root / s["reference_types"], files) if s.get("reference_types") else {}
    catalogs = (_read(root / s["catalogs"], files).get("catalogs") or {}) if s.get("catalogs") else {}
    for name, c in catalogs.items():
        c["entries"] = dict(c.get("entries") or {})
        for eid, e in c["entries"].items():
            if not isinstance(e, dict) or "label" not in e:
                raise ConfigError(f"catalog {name}: entry {eid} has no label")
    clients = (_read(root / s["clients"], files).get("clients") or {}) if s.get("clients") else {}

    labels: dict[str, Labels] = {}
    for rel in as_list(s.get("labels")):
        raw = _read(root / rel, files)
        labels[raw["language"]] = Labels(raw["language"], raw, categories)
    default_lang = s.get("default_language") or next(iter(labels), "en")

    w = s.get("warnings") or {}
    warning_default = Duration.of(w["default"]) if w.get("default") else None
    warning_by_unit = {parse_unit(k): Duration.of(v) for k, v in (w.get("by_unit") or {}).items() if v}

    templates: dict[str, Template] = {}
    codes: dict[str, dict] = {"start_points": {}, "events": {}, "attributes": {}}
    frameworks: dict[str, object] = {}

    def add_codes(raw: dict) -> None:
        for group in codes:
            codes[group].update((raw or {}).get(group) or {})

    for rel in as_list(s.get("frameworks")):
        fw = _read(root / rel, files)
        fid = fw.get("framework", Path(rel).parent.name)
        frameworks[fid] = fw.get("name", fid)
        for code, raw in (fw.get("calculation_rules") or {}).items():
            if code in rules:
                raise ConfigError(f"calculation rule {code} is defined twice")
            rules[code] = CalcRule.from_config(code, raw)
        add_codes(fw.get("codes"))
        for raw in fw.get("templates") or []:
            t = parse_template(raw, fid, fw.get("default_rule"))
            if t.id in templates:
                raise ConfigError(f"template {t.id} is defined twice")
            templates[t.id] = t

    from .process import Process     # late import: process uses the template parser
    processes = []
    for rel in as_list(s.get("processes")):
        raw = _read(root / rel, files)
        p = Process.from_config(raw)
        add_codes(raw.get("codes"))
        for t in p.templates.values():
            if t.id in templates:
                raise ConfigError(f"template {t.id} is defined twice")
            templates[t.id] = t
        processes.append(p)

    digest = hashlib.sha256()
    for f in files:
        digest.update(f.name.encode())
        digest.update(f.read_bytes())

    cfg = Config(
        root=root, version=str(s.get("version", "0")), digest=digest.hexdigest()[:12],
        default_jurisdiction=default_jid, default_language=default_lang,
        languages=list(s.get("languages") or labels), jurisdictions=jurisdictions, national_rules=national,
        rules=rules, categories=categories, reference_types=refs_raw.get("reference_types") or {},
        catalogs=catalogs, labels=labels, clients=clients,
        warning_default=warning_default, warning_by_unit=warning_by_unit, templates=templates, codes=codes,
        processes=processes, adhoc_rule=str(s.get("adhoc_rule") or NATIONAL), frameworks=frameworks,
        statistics={"pseudonymize": True, "salt_env": "TIME_LIMITS_STATS_SALT", "min_count": 0,
                    **(s.get("statistics") or {})},
        files=files, notes=notes)
    _validate(cfg)
    return cfg


def _validate(cfg: Config) -> None:
    errors: list[str] = []
    if cfg.adhoc_rule != NATIONAL and cfg.adhoc_rule not in cfg.rules:
        errors.append(f"adhoc_rule {cfg.adhoc_rule} is not defined")
    for jid, code in cfg.national_rules.items():
        if code not in cfg.rules:
            errors.append(f"jurisdiction {jid}: national_rule {code} is not defined")
    for lang in cfg.languages:
        if lang not in cfg.labels:
            errors.append(f"language {lang} has no labels file")
    st = cfg.statistics
    if not isinstance(st.get("min_count", 0), int) or st.get("min_count", 0) < 0:
        errors.append("statistics.min_count must be an integer >= 0")
    if st.get("pseudonymize") and not os.environ.get(st.get("salt_env") or ""):
        cfg.notes.append(f"statistics: the environment variable {st.get('salt_env')} is not set. "
                         "Pseudonyms use a development salt and must not be used in production")
    for key, spec in cfg.reference_types.items():
        if spec.get("catalog") and spec["catalog"] not in cfg.catalogs:
            errors.append(f"reference type {key}: unknown catalog {spec['catalog']}")
    if errors:
        raise ConfigError("invalid configuration:\n  " + "\n  ".join(errors))
    for t in cfg.templates.values():
        e, n = cfg.check_template(t)
        errors += e
        cfg.notes += n
    for p in cfg.processes:
        for c in p.counters.values():
            if c["category"] not in cfg.categories:
                errors.append(f"process {p.id} counter {c['id']}: unknown category {c['category']}")
        errors += p.validate(cfg)
    for cid, c in cfg.clients.items():
        for key in ("templates", "events", "attributes", "cases"):
            if not isinstance(c.get(key, []), list):
                errors.append(f"client {cid}: {key} must be a list")
    if errors:
        raise ConfigError("invalid configuration:\n  " + "\n  ".join(errors))
