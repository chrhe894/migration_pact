#!/usr/bin/env python3
"""Genererar sidan Fristmodell från docs/shared/time-limits/data/fristmodell.yaml.

Kontrollerar också att alla koder (attribut, startpunkter, händelser) finns i katalogerna.

Användning:
    python scripts/gen-fristmodell.py
"""
import re
import sys
from collections import OrderedDict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "shared" / "time-limits" / "data" / "fristmodell.yaml"
OUT = ROOT / "docs" / "shared" / "time-limits" / "concepts" / "fristmodell.md"
WORK = ROOT / "docs" / "shared" / "time-limits" / "tmp-fristmodell-arbetssida.md"

TYP = OrderedDict([
    ("FÖRLÄNGNING", "Förlängning"),
    ("FÖRKORTNING", "Förkortning"),
    ("FRYSNING", "Frysning"),
    ("UPPSKJUTANDE", "Uppskjutande"),
    ("FÖRFARANDEBYTE", "Förfarandebyte"),
    ("FÖLJD_UTEBLIR", "Följd uteblir"),
    ("INGEN_PÅVERKAN", "Ingen påverkan"),
])
UTL = {"DIREKT": "Gäller direkt", "MYNDIGHET": "Myndigheten beslutar", "DOMSTOL": "Domstol",
       "RÅDSBESLUT": "Rådsbeslut", "ANNAN_STAT": "Annan stat", "AVTAL": "Avtal"}
AKTER = ["AMMR", "Screening", "Eurodac", "APR", "Mottagandedirektivet", "2024/1349"]
AKTRUBRIK = {
    "AMMR": "AMMR, genomförandeförordning 2025/2055 och krisförordningen art. 12",
    "Screening": "Screening",
    "Eurodac": "Eurodac",
    "APR": "APR och krisförordningen art. 10–11",
    "Mottagandedirektivet": "Mottagandedirektivet",
    "2024/1349": "Gränsförfarandet för återvändande (2024/1349)",
}


def esc(t):
    return str(t).replace("|", "\\|").replace("\n", " ")


def dur(x):
    v, u = x
    if v == 1:
        u = {"månader": "månad", "veckor": "vecka", "dagar": "dag", "timmar": "timme",
             "arbetsdagar": "arbetsdag"}.get(u, u)
    return f"{v} {u}"


def starts(s):
    return s if isinstance(s, list) else [s]


def code(c):
    return f"`{c}`"


def ny_frist(f, a):
    s = a["sätt"]
    hogst = "högst " if a.get("högst") else ""
    if s == "ERSÄTT":
        txt = hogst + dur(a["längd"])
        if a.get("till"):
            txt = f"till {code(a['till'])}, {txt}"
        return txt
    if s == "TILLÄGG":
        txt = "+" + hogst + dur(a["längd"])
        base = f["längd"]
        if base[1] == a["längd"][1]:
            txt += f" (totalt {'högst ' if a.get('högst') else ''}{dur([base[0] + a['längd'][0], base[1]])})"
        return txt
    if s == "SAMMA":
        return dur(a["längd"]) + " på nytt"
    if s == "TILL_HÄNDELSE":
        return f"till {code(a['till'])}"
    if s == "ENLIGT_AVTAL":
        return "enligt avtal"
    if s == "INGEN":
        return f"till {code(a['till'])}" if a.get("till") else "—"
    raise ValueError(s)


def validate(d):
    A, S, H = set(d["attribut"]), set(d["startpunkter"]), set(d["händelser"])
    ids = set()
    for f in d["frister"]:
        assert f["id"] not in ids, f["id"]
        ids.add(f["id"])
        assert f["akt"] in AKTER, f["akt"]
        for x in starts(f["start"]):
            assert x in S, (f["id"], x)
        for a in f["åtgärder"]:
            assert a["typ"] in TYP, (f["id"], a["typ"])
            assert a["utlöses"] in UTL, (f["id"], a["utlöses"])
            for x in a["attribut"] + a.get("utesluter", []):
                assert x in A, (f["id"], x)
            if "ny_start" in a:
                assert a["ny_start"] in S, (f["id"], a["ny_start"])
            if "till" in a:
                assert a["till"] in H, (f["id"], a["till"])
            if a["sätt"] in ("ERSÄTT", "TILLÄGG", "SAMMA"):
                assert "längd" in a and a["längd"][1] in d["enheter"], (f["id"], a)


def main():
    d = yaml.safe_load(DATA.read_text(encoding="utf-8"))
    validate(d)
    fr = d["frister"]
    used = {}
    for f in fr:
        for a in f["åtgärder"]:
            for x in a["attribut"]:
                used.setdefault(x, []).append(f["id"])

    o = []
    o.append("""---
tags:
  - shared
  - tidsfrister
  - koncept
---

# Fristmodell med åtgärdsattribut

> Sidan genereras av `scripts/gen-fristmodell.py` från [`data/fristmodell.yaml`](../data/fristmodell.yaml). Ändra i YAML-filen, inte här.

## Syfte

Modellen beskriver varje tidsfrist en gång och samlar alla sätt den kan ändras i en meny av **åtgärder**. Varje åtgärd utlöses av ett eller flera **åtgärdsattribut**, alltså skälet till ändringen. Åtgärden anger den nya längden, en eventuell **ny startpunkt** och vad som krävs. Modellen ersätter raderna på [arbetssidan](../tmp-forlangning-frysning-per-doman.md), där samma frist ofta stod på flera rader. Kolumnen *Tidigare rad* visar sambandet.

Underlag och detaljer finns på [Frysning och förlängning](frysning-och-forlangning.md) och [Konsekvens vid överskriden frist](konsekvens-vid-overskriden-frist.md).

---

## Så läses modellen

```text
FRIST
  id, namn, akt, källa
  längd        ordinarie längd (värde, enhet)
  start        startpunkt (S-kod), ibland flera alternativ
  följd        vad som händer om fristen passeras
  åtgärder     meny av ÅTGÄRDER

ÅTGÄRD
  attribut     ett eller flera åtgärdsattribut. Alla måste vara aktiva
  typ          Förlängning | Förkortning | Frysning | Uppskjutande |
               Förfarandebyte | Följd uteblir | Ingen påverkan
  sätt         ERSÄTT    ny total längd
               TILLÄGG   läggs till den ordinarie längden
               SAMMA     samma längd igen från en ny startpunkt
               TILL_HÄNDELSE  fristen gäller tills en händelse (H-kod)
               ENLIGT_AVTAL   längden står i en överenskommelse
               INGEN     fristen ändras inte
  längd        värde och enhet. "högst" betyder att längden är ett tak
  ny_start     ny startpunkt (S-kod). Saknas den gäller fristens startpunkt
  utlöses      Gäller direkt | Myndigheten beslutar | Domstol | Rådsbeslut | Annan stat | Avtal
  krav         vad som måste göras, till exempel en underrättelse
  följd        följd om den ändrade fristen passeras, när den skiljer sig
  återgång     den ordinarie fristen gäller igen när den ändrade passeras
  utesluter    attribut som inte får kombineras med åtgärden
```

**Beräkning i ett system:**

1. Hämta fristen och dess startpunkt. Slutdatum = startdatum + längd, enligt beräkningsreglerna i respektive akt (till exempel APR art. 73 och AMMR art. 75).
2. När ett åtgärdsattribut registreras på ärendet: välj de åtgärder där alla attribut är aktiva. En åtgärd med två attribut (till exempel `FÖRVAR` + `SUSP`) går före åtgärder med ett av dem.
3. Har åtgärden `ny_start`: vänta på den händelsen och räkna från dess datum. Annars räkna från fristens startpunkt.
4. Spara attribut, datum, beslutsfattare och källa. Det behövs för att kunna visa varför fristen ändrades.
5. Kontrollera `utesluter` innan åtgärden läggs på.

**Exempel (F-AMMR-46).** Framställan godtas 1 mars 2027, alltså `S-GODT`. Slutdatum 1 september 2027. Personen avviker. Attributet `AVVIK` läggs på, och åtgärden kräver en underrättelse. Sverige underrättar 15 maj 2027 (`S-UNDERR`). Nytt slutdatum är senast 15 maj 2030.

**Typer som inte ändrar längden:**

- **Uppskjutande:** förfarandet eller verkställigheten står still, men fristen löper. Taket anges i *Ny frist*.
- **Förfarandebyte:** fristen upphör och ärendet går över till ett annat förfarande med egen frist.
- **Följd uteblir:** fristen löper ut, men följden inträder inte så länge attributet gäller.
- **Ingen påverkan:** texten säger uttryckligen att attributet inte ändrar fristen. Det är med för att systemet ska kunna avvisa en felaktig förlängning.

---

## Åtgärdsattribut

*Slag* anger om attributet gäller ett enskilt ärende, ett läge för myndigheten eller staten, eller kräver ett EU-beslut.

| Kod | Namn | Beskrivning | Slag | Används i |
|-----|------|-------------|------|-----------|""")
    for k, v in d["attribut"].items():
        frs = ", ".join(f"[{i}](#{i.lower()})" for i in dict.fromkeys(used.get(k, [])))
        o.append(f"| {code(k)} | {esc(v['namn'])} | {esc(v['beskrivning'])} | {v['slag']} | {frs} |")
    o.append("")
    o.append("## Startpunkter och händelser")
    o.append("")
    o.append("| Kod | Betydelse |")
    o.append("|-----|-----------|")
    for k, v in d["startpunkter"].items():
        o.append(f"| {code(k)} | {esc(v)} |")
    for k, v in d["händelser"].items():
        o.append(f"| {code(k)} | {esc(v)} |")
    o.append("")
    o.append("`S-` är en startpunkt som en frist räknas från. `H-` är en händelse som avslutar en frist eller en spärr.")
    o.append("")

    for akt in AKTER:
        fl = [f for f in fr if f["akt"] == akt]
        if not fl:
            continue
        o.append("---")
        o.append("")
        o.append(f"## {AKTRUBRIK[akt]}")
        o.append("")
        for f in fl:
            o.append(f"### {f['id']}")
            o.append("")
            st = " eller ".join(code(x) for x in starts(f["start"]))
            o.append(f"**{esc(f['namn'])}.** {dur(f['längd'])} från {st}. Källa: {esc(f['källa'])}. Process: {f['process'][0]} → {f['process'][1]}.")
            o.append("")
            o.append(f"Följd om fristen passeras: {esc(f['följd'])}.")
            if f.get("startnot"):
                o.append("")
                o.append(f"Startpunkt: {esc(f['startnot'])}.")
            if f.get("varianter"):
                o.append("")
                o.append(f"Varianter: {esc(f['varianter'])}.")
            o.append("")
            if not f["åtgärder"]:
                o.append("Inga åtgärder. Fristen kan inte förlängas, förkortas eller frysas.")
                o.append("")
                continue
            o.append("| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |")
            o.append("|----------|-----|----------|---------------|---------|------|-------|-------|--------------|")
            for a in f["åtgärder"]:
                attr = " + ".join(code(x) for x in a["attribut"])
                ns = code(a["ny_start"]) if a.get("ny_start") else "Oförändrad"
                krav = a.get("krav", "")
                if a.get("utesluter"):
                    krav = (krav + ". " if krav else "") + "Får inte kombineras med " + ", ".join(code(x) for x in a["utesluter"])
                if a.get("oklart"):
                    krav = (krav + ". " if krav else "") + "**Oklart:** " + a["oklart"]
                fo = a.get("följd", "Som fristen")
                if a.get("återgång"):
                    fo += ". Den ordinarie fristen gäller sedan igen"
                o.append(f"| {attr} | {TYP[a['typ']]} | {esc(ny_frist(f, a))} | {ns} | {UTL[a['utlöses']]} | {esc(krav) or '—'} | {esc(fo)} | {esc(a['källa'])} | {esc(a.get('tidigare', '—'))} |")
            o.append("")

    # Tidigare rader
    o.append("---")
    o.append("")
    o.append("## Från arbetssidan till modellen")
    o.append("")
    o.append("| Tidigare rad | Frist | Attribut |")
    o.append("|--------------|-------|----------|")
    rows = []
    for f in fr:
        for a in f["åtgärder"]:
            for t in re.split(r",\s*", str(a.get("tidigare", ""))):
                if t:
                    rows.append((t, f["id"], " + ".join(a["attribut"])))
    for t, txt in d.get("tidigare_utan_åtgärd", {}).items():
        rows.append((t, "—", txt))

    def key(r):
        m = re.match(r"([A-Z]*)(\d+)(.*)", r[0])
        pre = {"": 0, "S": 1, "K": 2, "FK": 3}.get(m.group(1), 9) if m else 9
        return (pre, int(m.group(2)) if m else 0, m.group(3) if m else r[0])
    seen = OrderedDict()
    for r in sorted(rows, key=key):
        seen.setdefault((r[0], r[1]), []).append(r[2])
    for (t, fid), attrs in seen.items():
        link = f"[{fid}](#{fid.lower()})" if fid != "—" else "—"
        o.append(f"| {t} | {link} | {esc(', '.join(dict.fromkeys(attrs)))} |")
    o.append("")
    n_a = sum(len(f["åtgärder"]) for f in fr)
    o.append(f"Modellen har {len(fr)} frister, {n_a} åtgärder och {len(d['attribut'])} åtgärdsattribut.")
    o.append("")
    OUT.write_text("\n".join(o), encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(fr)} frister, {n_a} åtgärder, {len(d['attribut'])} attribut")
    work_page(d)


ORDNING = ["Screening", "Registrering", "Eurodac", "Ansvar", "Solidaritet", "Asylförfarande",
           "Gränsförfarande", "Återvändande vid gräns"]


def work_page(d):
    """Arbetssida i samma stil som tmp-forlangning-frysning-per-doman.md."""
    fr = sorted(d["frister"], key=lambda f: (ORDNING.index(f["process"][0]), ORDNING.index(f["process"][1])))
    A = d["attribut"]
    o = ["""---
search:
  exclude: true
---

# Fristmodell (arbetssida)

> **Tillfällig arbetssida.** Sidan finns inte i menyn och är utesluten från sökningen. Den genereras av `scripts/gen-fristmodell.py` från `data/fristmodell.yaml`, så ändringar här skrivs över.
> Kolumner markerade med * är förifyllda. Övriga kolumner är tomma för ifyllnad.
> Fullständig beskrivning: [Fristmodell med åtgärdsattribut](concepts/fristmodell.md). Den gamla arbetssidan finns kvar: [Förlängning, frysning och förkortning per domän](tmp-forlangning-frysning-per-doman.md).

**Så är sidan uppbyggd**

- **Frister:** varje frist står en gång, med ordinarie längd, startpunkt och följd. Raderna följer [livscykeln](../../CASE_LIFECYCLE.md) efter var fristen startar.
- **Åtgärdsmeny:** för varje frist de åtgärder som kan ändra den. *Åtgärdsattribut* är skälet. *Ny startpunkt* är tom när fristen räknas från sin ordinarie startpunkt.
- **Åtgärdsattribut:** katalog med koder. *Omfattning* anger på vilken nivå ett läge gäller, till exempel om ett högt tryck kan gälla en region.

## Frister

| # | Status | Processlista - start * | Processlista stopp * | Kortnamn * | Ordinarie frist * | Startpunkt * | Följd om fristen passeras * | Åtgärder * | Aktivitet - start | Aktivitet - stopp | Flöde - start | Händelse - start | Flöde - stopp | Händelse - stopp |
|---|--------|------------------------|----------------------|------------|-------------------|--------------|-----------------------------|------------|-------------------|-------------------|---------------|------------------|---------------|------------------|"""]
    for f in fr:
        st = " eller ".join(code(x) for x in starts(f["start"]))
        n = len(f["åtgärder"])
        o.append(f"| {f['id']} | | {f['process'][0]} | {f['process'][1]} | {esc(f['namn'])} ({esc(f['källa'])}) | {dur(f['längd'])} | {st} | {esc(f['följd'])} | {n if n else '—'} | | | | | | |")
    o.append("")
    o.append("## Åtgärdsmeny")
    o.append("")
    o.append("| Frist * | Åtgärdsattribut * | Typ * | Ny frist * | Ny startpunkt * | Utlöses * | Omfattning * | Krav * | Källa * | Tidigare rad * |")
    o.append("|---------|-------------------|-------|------------|-----------------|---------|--------------|--------|---------|----------------|")
    for f in fr:
        for a in f["åtgärder"]:
            attr = " + ".join(code(x) for x in a["attribut"])
            omf = "; ".join(dict.fromkeys(A[x].get("omfattning", "Ärendet") for x in a["attribut"]))
            krav = a.get("krav", "")
            if a.get("utesluter"):
                krav = (krav + ". " if krav else "") + "Inte med " + ", ".join(code(x) for x in a["utesluter"])
            o.append(f"| {f['id']} | {attr} | {TYP[a['typ']]} | {esc(ny_frist(f, a))} | {code(a['ny_start']) if a.get('ny_start') else ''} | {UTL[a['utlöses']]} | {esc(omf)} | {esc(krav)} | {esc(a['källa'])} | {esc(a.get('tidigare', ''))} |")
    o.append("")
    o.append("## Åtgärdsattribut")
    o.append("")
    o.append("| Kod * | Namn * | Slag * | Omfattning * | Beskrivning * |")
    o.append("|-------|--------|--------|--------------|---------------|")
    for k, v in A.items():
        o.append(f"| {code(k)} | {esc(v['namn'])} | {v['slag']} | {esc(v.get('omfattning', 'Ärendet'))} | {esc(v['beskrivning'])} |")
    o.append("")
    o.append("## Startpunkter och händelser")
    o.append("")
    o.append("| Kod * | Betydelse * |")
    o.append("|-------|-------------|")
    for k, v in list(d["startpunkter"].items()) + list(d["händelser"].items()):
        o.append(f"| {code(k)} | {esc(v)} |")
    o.append("")
    WORK.write_text("\n".join(o), encoding="utf-8")
    print(f"{WORK.relative_to(ROOT)}: arbetssida")


if __name__ == "__main__":
    sys.exit(main())
