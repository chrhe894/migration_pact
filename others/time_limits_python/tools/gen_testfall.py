"""Writes docs/testfall.md from the test cases and the requirements.

Sources:
    tests/*.yaml          test cases (id, name, covers, mode, description, steps)
    examples/*.yaml       examples, which are also test cases
    tests/coverage.yaml   requirements checked in every run, and requirements without an automated test
    docs/krav.md          requirement ids, levels and texts

Run from time_limits_app/:

    python tools/gen_testfall.py            write the file
    python tools/gen_testfall.py --check    exit 1 if the file is out of date or a requirement has no coverage
"""
from __future__ import annotations

import argparse
import re
import os
import sys
from pathlib import Path

import yaml

CODE = Path(__file__).resolve().parent.parent
APP = Path(os.environ.get("TIME_LIMITS_APP_DIR") or CODE.parents[1] / "time_limits_app")
KRAV = APP / "docs" / "krav.md"
OUT = APP / "docs" / "testfall.md"
COVERAGE = APP / "tests" / "coverage.yaml"

ROW = re.compile(r"^\|\s*([A-ZÅÄÖ]+-\d+)\s*\|\s*(.+?)\s*\|\s*(Ska|Bör)\s*\|")
SECTION = re.compile(r"^##\s+(.+)$")
MODE = {"both": "direkt och tjänst", "direct": "direkt", "service": "tjänst"}
STATUS = {"review": "Granskning", "not_built": "Inte byggt", "outside": "Utanför appen"}


def esc(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def short(text: str, n: int = 90) -> str:
    text = re.sub(r"\*\*|`", "", text)
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def requirements() -> list[dict]:
    out, section = [], ""
    for line in KRAV.read_text(encoding="utf-8").splitlines():
        m = SECTION.match(line)
        if m:
            section = m.group(1)
            continue
        m = ROW.match(line)
        if m:
            out.append({"id": m.group(1), "text": m.group(2), "level": m.group(3), "section": section})
    return out


def load_cases() -> list[dict]:
    cases = []
    for folder in ("tests", "examples"):
        for f in sorted((APP / folder).glob("*.yaml")):
            if f.name == "coverage.yaml":
                continue
            raw = yaml.safe_load(f.read_text(encoding="utf-8"))
            if not raw.get("id"):
                raise ValueError(f"{folder}/{f.name}: id is missing")
            raw["_file"] = f"{folder}/{f.name}"
            cases.append(raw)
    ids = [c["id"] for c in cases]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"duplicate test case ids: {sorted(dupes)}")
    return sorted(cases, key=lambda c: (c["id"].startswith("EX"), c["id"]))


# ---------------------------------------------------------------------- rendering steps
def dur(x) -> str:
    if x is None:
        return "ingen fast längd"
    if isinstance(x, list):
        return f"{x[0]} {x[1]}"
    return str(x)


def code(x) -> str:
    return f"`{x}`"


def codes(x) -> str:
    return " + ".join(code(c) for c in (x if isinstance(x, list) else [x]))


def data(d: dict) -> str:
    return ", ".join(f"{k}={v}" for k, v in d.items())


def action(step: dict) -> str:
    parts = []
    if step.get("tick"):
        parts.append("Schemaläggaren anropar `tick`")
    if "create" in step:
        t = f"Skapa frist {code(step['create'])}"
        if step.get("wait"):
            t += ", vänta på startpunkten"
        elif step.get("start_code"):
            t += f" med startpunkt {code(step['start_code'])}"
        if step.get("warning"):
            t += f", egen varningsgräns {dur(step['warning'])}"
        if step.get("references"):
            t += f", referenser {data(step['references'])}"
        parts.append(t)
    if "adhoc" in step:
        a = step["adhoc"]
        t = f"Skapa frist on demand {code(a.get('template_id', '?'))} \"{a['name']}\": {dur(a.get('duration'))}"
        for key, label in (("start", "start"), ("rule", "regel"), ("warning", "varningsgräns"),
                           ("on_warning", "händelse vid varning"), ("target", "mål"), ("stop", "stopp")):
            if a.get(key) is not None:
                value = a[key]
                value = dur(value) if key in ("warning", "target") else (
                    ", ".join(value) if isinstance(value, list) else value)
                t += f", {label} {value}"
        if a.get("backward"):
            t += ", räknas bakåt"
        parts.append(t)
    if "attribute" in step:
        t = f"Lägg på attribut {codes(step['attribute'])} på {code(step['deadline'])}"
        if step.get("requested"):
            t += f", begärd längd {dur(step['requested'])}"
        parts.append(t)
    if "event" in step:
        t = f"Registrera händelsen {code(step['event'])}"
        if step.get("data"):
            t += f" ({data(step['data'])})"
        parts.append(t)
    if step.get("occurred"):
        parts.append(f"inträffade {step['occurred']} (bakdaterad)")
    if "define_template" in step:
        d = step["define_template"]
        name = d.get("name")
        name = name.get("sv") if isinstance(name, dict) else name
        parts.append(f"Spara mallen {code(d.get('id'))} \"{name}\" som utkast"
                     + (f": {dur(d.get('duration'))}" if d.get("duration") else "")
                     + (f", {len(d.get('actions') or [])} åtgärder" if d.get("actions") else ""))
    if "publish_template" in step:
        p = step["publish_template"]
        parts.append(f"Publicera mallen {code(p['id'] if isinstance(p, dict) else p)}")
    if "retire_template" in step:
        parts.append(f"Avveckla mallen {code(step['retire_template'])}")
    if step.get("template_version") is not None:
        parts.append(f"version {step['template_version']}")
    if step.get("client"):
        parts.append(f"som klient `{step['client']}`")
    if step.get("key"):
        parts.append(f"idempotensnyckel `{step['key']}`")
    if "run" in step:
        parts.append("Kör `" + " ".join(str(x) for x in step["run"]) + "`")
    if step.get("report"):
        parts.append("Skriv ut rapporten")
    if step.get("note"):
        parts.append(f"({step['note']})")
    if step.get("rollup"):
        parts.append("Dygnsräkning (`daily_rollup`)")
    if not parts and "time" in step and "expect_stats" not in step:
        return "Flytta klockan"
    return ", ".join(parts) if parts else "—"


def expect_one(spec: dict) -> str:
    bits = []
    for key, label in (("kind", "typ"), ("status", "status"), ("end", "slut"), ("duration", "längd"),
                       ("level", "nivå"), ("flags", "egenskap"), ("target_end", "mål")):
        if key in spec:
            bits.append(f"{label} {'—' if spec[key] is None else spec[key]}")
    for text in (spec.get("explain") if isinstance(spec.get("explain"), list) else
                 [spec["explain"]] if spec.get("explain") else []):
        bits.append(f"stegen innehåller \"{text}\"")
    return f"{code(spec['deadline'])}: " + ", ".join(bits)


def expected(step: dict) -> str:
    out = []
    if "expect" in step:
        specs = step["expect"] if isinstance(step["expect"], list) else [step["expect"]]
        out += [expect_one(s) for s in specs]
    if "expect_rejection" in step:
        out.append("Åtgärden avvisas" if step["expect_rejection"] else "Åtgärden avvisas inte")
    if "expect_error" in step:
        e = step["expect_error"]
        t, c = (e["type"], e.get("contains")) if isinstance(e, dict) else (e, None)
        out.append(f"Fel `{t}`" + (f" med \"{c}\"" if c else "") + ". Inget sparas")
    if "expect_reply" in step:
        out.append("Svaret har " + data(step["expect_reply"]))
    for text in (step["expect_log"] if isinstance(step.get("expect_log"), list) else
                 [step["expect_log"]] if step.get("expect_log") else []):
        out.append(f"Loggen innehåller \"{text}\"")
    if "expect_outcome" in step:
        s = step["expect_outcome"]
        t = f"Följder{' för ' + code(s['deadline']) if s.get('deadline') else ''}: {s.get('count', 1)} st"
        if s.get("status"):
            t += f" med status {s['status']}"
        if s.get("category"):
            t += f", kategori {s['category']}"
        if s.get("date"):
            t += f", senast {s['date']}"
        out.append(t)
    if "expect_warning" in step:
        s = step["expect_warning"]
        out.append(f"Varningar för {code(s.get('deadline', 'alla'))}: {s.get('count', 1)} st"
                   + (f", senast {s['date']}" if s.get("date") else ""))
    if "expect_counter" in step:
        s = step["expect_counter"]
        out.append(f"Räknaren {code(s['id'])} når taket {s.get('cap_reached') or '— (ingen pågående period)'}")
    if "expect_find" in step:
        s = step["expect_find"]
        crit = ", ".join(f"{k} {data(v) if isinstance(v, dict) else v}" for k, v in s.items() if k != "count")
        out.append(f"Sökning på {crit} ger {s.get('count', 1)} frist(er)")
    if "expect_catalog" in step:
        s = step["expect_catalog"]
        if s.get("present") is False:
            out.append(f"Katalogen har inte mallen {code(s['template'])}")
        else:
            bits = [f"{k} {v}" for k, v in s.items() if k in ("version", "status", "origin", "name")]
            if s.get("action_labels"):
                bits.append("åtgärder med texten " + ", ".join(f'"{x}"' for x in s["action_labels"]))
            for k, v in (s.get("reference_labels") or {}).items():
                bits.append(f"{k} har texten " + ("— (okänt id)" if v is None else f'"{v}"'))
            out.append(f"Katalogen har mallen {code(s['template'])}: " + ", ".join(bits))
    if "expect_labels" in step:
        s = step["expect_labels"]
        bits = []
        if "template_version" in s:
            bits.append(f"mallversion {s['template_version']}")
        if s.get("description"):
            bits.append("beskrivande text")
        for group in ("references", "codes", "attributes"):
            for k, v in (s.get(group) or {}).items():
                bits.append(f"{k}: " + ("— (okänt id)" if v is None else f'"{v}"'))
        out.append(f"Texter för {code(s['deadline'])}: " + ", ".join(bits))
    if "expect_stats" in step:
        s = step["expect_stats"]
        names = {"kpis": "Nyckeltal", "current": "Läget nu", "daily": "Dygnsräkning", "events": "Historik",
                 "deadlines": "Direktdata"}
        args = s.get("args") or {}
        t = f"{names[s['query']]}"
        if args:
            t += " (" + ", ".join(f"{k} {', '.join(map(str, v)) if isinstance(v, list) else data(v) if isinstance(v, dict) else v}"
                                  for k, v in args.items()) + ")"
        if s.get("client"):
            t += f" som klient `{s['client']}`"
        if s.get("error"):
            t += f": fel `{s['error']}`"
        if "rows" in s:
            t += f": {s['rows']} rader"
        if s.get("row"):
            t += f". Raden {data(s['row'])}"
        if s.get("values"):
            t += ": " + data(s["values"])
        if s.get("meta"):
            t += ". Metadata: " + data(s["meta"])
        if s.get("absent"):
            t += f". Svaret innehåller inte \"{s['absent']}\""
        if s.get("note"):
            t += f" ({s['note']})"
        out.append(t)
    if "expect_outbox" in step:
        s = step["expect_outbox"]
        out.append(f"Outboxen har {s.get('count')} meddelanden" + (f": {', '.join(s['kinds'])}" if s.get("kinds") else ""))
    if "expect_case" in step:
        labels = {"commands": "kommandon i loggen", "next_due": "nästa tidpunkt", "clock": "klocka", "exists": "finns"}
        out.append("Ärendet: " + ", ".join(f"{labels.get(k, k)} {'—' if v is None else v}"
                                            for k, v in step["expect_case"].items()))
    if "run" in step:
        out.append(f"Avslutas med kod {step.get('expect_exit', 0)}")
        for text in (step["expect_output"] if isinstance(step.get("expect_output"), list) else
                     [step["expect_output"]] if step.get("expect_output") else []):
            out.append(f"Utskriften innehåller \"{text}\"")
        for text in (step["expect_no_output"] if isinstance(step.get("expect_no_output"), list) else
                     [step["expect_no_output"]] if step.get("expect_no_output") else []):
            out.append(f"Utskriften innehåller inte \"{text}\"")
    return "<br>".join(esc(x) for x in out) if out else ""


# ---------------------------------------------------------------------- document
def build() -> tuple[str, list[str]]:
    reqs = requirements()
    cases = load_cases()
    cov = yaml.safe_load(COVERAGE.read_text(encoding="utf-8")) or {}
    every, service, manual = cov.get("every_run") or {}, cov.get("service_runs") or {}, cov.get("manual") or {}
    known = {r["id"] for r in reqs}
    problems = []
    by_req: dict[str, list[str]] = {r["id"]: [] for r in reqs}
    for c in cases:
        for rid in c.get("covers") or []:
            if rid not in known:
                problems.append(f"{c['id']}: unknown requirement {rid}")
            else:
                by_req[rid].append(c["id"])
    for group, items in (("every_run", every), ("service_runs", service), ("manual", manual)):
        for rid in items:
            if rid not in known:
                problems.append(f"coverage.yaml {group}: unknown requirement {rid}")
    for r in reqs:
        if not by_req[r["id"]] and r["id"] not in every and r["id"] not in service and r["id"] not in manual:
            problems.append(f"{r['id']} ({r['level']}) has no test case and no entry in coverage.yaml")

    o = ["# Testfall: tidsfristmotor och tidsfristtjänst", "",
         "Genererad av `tools/gen_testfall.py` från [`tests/`](../tests/), [`examples/`](../examples/) och "
         "[`tests/coverage.yaml`](../tests/coverage.yaml). Ändra inte filen för hand. Kraven finns i [krav.md](krav.md).",
         "", "## Köra testfallen", "",
         "```bash",
         "python -m time_limits test --quiet           # alla testfall och exempel, i sina lägen",
         "python -m time_limits test --only 'TC-BER-*'  # ett urval",
         "python -m time_limits run tests/tc_ber_02_helgdagar_regler.yaml            # ett testfall, direkt",
         "python -m time_limits run --service tests/tc_db_01_tick_outbox.yaml        # ett testfall, genom tjänsten",
         "python tools/gen_testfall.py --check         # dokumentet är aktuellt och alla krav har täckning",
         "```", "",
         "Ett testfall körs i ett eller två **lägen**:", "",
         "- **direkt:** kommandona tillämpas på motorn i minnet.",
         "- **tjänst:** varje steg är ett kommando till `Service` med SQLite i minnet. Kontrollerna görs på ärendet "
         "som byggs om från kommandologgen. I slutet kontrolleras att det ombyggda ärendet är identiskt med samma "
         "kommandon körda i minnet, och att outboxen har ett meddelande per varning, följd och återkallad följd.",
         "",
         "Tider utan klockslag betyder kl. 12:00. Ett tidssteg flyttar klockan och behandlar varningar och utgångar "
         "fram till tiden. I tjänsteläget sparas det som ett `advance`-kommando. Ett tidssteg med `tick` anropar i "
         "stället schemaläggarens `tick`, som bara flyttar klockan om något är på tur.",
         "", f"Antal: {len(cases)} testfall och exempel, {sum(1 for r in reqs if r['level'] == 'Ska')} Ska-krav, "
         f"{sum(1 for r in reqs if r['level'] == 'Bör')} Bör-krav.", "",
         "---", "", "## Spårbarhet: krav och testfall", "",
         "| Krav | Nivå | Krav i korthet | Testfall | Övrig täckning |",
         "|------|------|----------------|----------|----------------|"]
    for r in reqs:
        tcs = ", ".join(f"[{t}](#{anchor(t, cases)})" for t in by_req[r["id"]]) or "—"
        other = []
        if r["id"] in every:
            other.append("varje körning")
        if r["id"] in service:
            other.append("varje körning i tjänsteläget")
        if r["id"] in manual:
            other.append(STATUS[manual[r["id"]]["status"]].lower())
        o.append(f"| {r['id']} | {r['level']} | {esc(short(r['text']))} | {tcs} | {', '.join(other) or ''} |")
    o += ["", "**Varje körning:** " + " ".join(f"{k}: {esc(v)}" for k, v in every.items()), "",
          "**Varje körning i tjänsteläget:** " + " ".join(f"{k}: {esc(v)}" for k, v in service.items()), "",
          "---", "", "## Krav utan automatiskt testfall", "",
          "| Krav | Nivå | Typ | Kontroll |", "|------|------|-----|----------|"]
    level = {r["id"]: r["level"] for r in reqs}
    for rid, m in manual.items():
        o.append(f"| {rid} | {level.get(rid, '?')} | {STATUS[m['status']]} | {esc(m['procedure'])} |")
    o += ["", "---", "", "## Testfall", ""]
    for c in cases:
        o += [f"### {c['id']} {esc(c.get('name', ''))}", "",
              f"**Täcker:** {', '.join(c.get('covers') or []) or '—'}. **Läge:** {MODE[c.get('mode', 'both')]}. "
              f"**Fil:** [`{c['_file']}`](../{c['_file']}). **Ärende:** `{c.get('case', 'CASE')}`.", ""]
        if c.get("description"):
            o += [esc(c["description"]), ""]
        extra = []
        if c.get("language"):
            extra.append(f"språk `{c['language']}`")
        if (c.get("calendar") or {}).get("holidays"):
            extra.append("extra helgdagar " + ", ".join(f"{k} ({v})" for k, v in c["calendar"]["holidays"].items()))
        if c.get("warnings"):
            extra.append("egna varningsgränser")
        if c.get("statistics"):
            extra.append("statistikinställningar " + data(c["statistics"]))
        if extra:
            o += ["**Förutsättningar:** " + "; ".join(extra) + ".", ""]
        o += ["| # | Tid | Åtgärd | Förväntat |", "|---|-----|--------|-----------|"]
        now = ""
        for i, step in enumerate(c.get("steps") or [], 1):
            if "time" in step:
                now = str(step["time"])
            o.append(f"| {i} | {esc(now) if 'time' in step else ''} | {esc(action(step))} | {expected(step)} |")
        o.append("")
    return "\n".join(o) + "\n", problems


def anchor(tid: str, cases: list[dict]) -> str:
    c = next(x for x in cases if x["id"] == tid)
    # The same slug as GitHub and the VS Code preview: lower case, punctuation removed, each space a hyphen
    text = f"{tid} {c.get('name', '')}".lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.strip().replace(" ", "-")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--check", action="store_true")
    a = p.parse_args(argv)
    text, problems = build()
    for msg in problems:
        print("ERROR", msg, file=sys.stderr)
    if a.check:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != text:
            print(f"{OUT.relative_to(APP)} is out of date. Run python tools/gen_testfall.py", file=sys.stderr)
            return 1
        if problems:
            return 1
        print("up to date")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"{OUT.relative_to(APP)}: {text.count(chr(10) + '### ')} test cases")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
