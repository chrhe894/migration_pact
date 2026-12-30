"""The connected systems and the journeys of the individuals in the demo.

A journey is a list of steps: after a number of days and at a time of day, a system sends a
command to the service. The systems are the ones in prototype/config/clients.yaml.

The plan is deterministic. The same plan is computed every time the demo starts, and the clock
decides which steps have been carried out. The individual numbers have no personal data.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta

START_NOW = datetime(2027, 3, 15, 8, 0)      # the simulated "now" after a reset

SYSTEMS = {
    "mottagning": "Mottagning",
    "arendehantering": "Ärendehantering",
    "overklagande": "Överklagande",
    "forvar": "Förvar",
}


@dataclass
class Step:
    at: datetime
    individual: str
    client: str
    command: dict
    text: str
    journey: str = ""


@dataclass
class Journey:
    id: str
    name: str
    description: str
    steps: list = field(default_factory=list)       # (day, "HH:MM", client, command, text)


def _refs(process, activity=None, flow="ORDINARIE", **more):
    r = {"process": process, "flow_start": flow}
    if activity:
        r["activity_start"] = activity
    r.update(more)
    return r


def create(template, start_code=None, refs=None, **more):
    c = {"type": "create", "template": template}
    if start_code:
        c["start_code"] = start_code
    if refs:
        c["references"] = refs
    c.update(more)
    return c


def event(code, **more):
    return {"type": "event", "code": code, **more}


def attribute(deadline, *codes, **more):
    return {"type": "attribute", "deadline": deadline, "codes": list(codes), **more}


# ---------------------------------------------------------------------- journeys
def screening(variant: str) -> Journey:
    p = "GRANS-REG"
    late = variant == "late_eurodac"
    steps = [
        (0, "09:00", "mottagning", create("F-SCR-8-3", "S-OMHÄND", _refs(p, "OMHANDERTA")),
         "Personen omhändertas vid yttre gräns. Screeningen börjar"),
        (0, "09:05", "mottagning", create("F-EUR-22", "S-OMHÄND", _refs(p, "BIOMETRI")),
         "Fristen för biometri till Eurodac startar"),
        (4 if late else 1, "10:00" if late else "14:00", "mottagning", event("E-EURODAC-ÖVERFÖRT"),
         "Biometrin är överförd till Eurodac" + (" (sent)" if late else "")),
        (2, "10:00", "mottagning", event("S-GJORD"), "Personen ansöker om asyl vid gränsen"),
        (3, "13:00", "arendehantering", create("F-APR-27", "S-GJORD", _refs(p, "REGISTRERA"),
                                              occurred="__d2 10:00"),
         "Ärendet tas emot. Registreringsfristen räknas från ansökan vid gränsen"),
        (3, "13:05", "arendehantering", create("F-APR-27-3", "S-GJORD", _refs(p, "ANSOKAN-GRANS"),
                                              occurred="__d2 10:00"),
         "Fristen för underrättelse till registreringen (tre arbetsdagar)"),
        (3, "13:10", "arendehantering", attribute("F-APR-27", "ANNMYND", occurred="__d2 10:00"),
         "Ansökan gjordes hos en annan enhet: registreringsfristen räknas från att informationen kom"),
        (3, "13:15", "arendehantering", event("S-INFOMOTT"), "Informationen har kommit till registreringen"),
        (4, "16:00", "mottagning", event("E-SCREENING-KLAR"), "Screeningen är klar"),
        (6, "11:00", "arendehantering", event("S-REG"), "Ansökan registreras"),
        (6, "11:05", "arendehantering", create("F-APR-28", "S-REG", _refs(p, "INLAMNING")),
         "Fristen för att lämna in ansökan startar"),
        (15, "10:00", "arendehantering", event("S-INL"), "Ansökan lämnas in"),
        (15, "10:05", "arendehantering", create("F-APR-35-4", "S-INL", _refs("ASYL", "PROVA")),
         "Prövningen i sak startar"),
    ]
    if variant != "no_decision":
        steps.append((150, "14:00", "arendehantering", event("E-BESLUT-SAK"), "Beslut i sak"))
    return Journey("GRANS-REG", "Gränsen, registrering och prövning",
                   "Omhändertagande vid gränsen, registrering och prövning i sak", steps)


def asylum(variant: str) -> Journey:
    steps = [
        (0, "10:00", "arendehantering", event("S-INL"), "Ansökan lämnas in"),
        (0, "10:05", "arendehantering", create("F-APR-35-4", "S-INL", _refs("ASYL", "PROVA")),
         "Prövningen i sak startar (6 månader)"),
    ]
    if variant in ("extended", "extended_decided"):
        steps.append((120, "09:00", "arendehantering", attribute("F-APR-35-4", "KOMPLEX"),
                      "Komplexa omständigheter: fristen förlängs med högst 6 månader"))
    if variant == "extended_decided":
        steps.append((250, "15:00", "arendehantering", event("E-BESLUT-SAK"), "Beslut i sak"))
    return Journey("ASYL", "Prövning i sak", "Prövning av ansökan i sak", steps)


def dublin(variant: str) -> Journey:
    p = "DUBLIN-UT"
    flow = "AVVIKANDE" if variant == "absconded" else "ORDINARIE"
    steps = [
        (0, "10:00", "arendehantering", event("S-REG"), "Ansökan registreras. Träff i Eurodac på annan stat"),
        (0, "10:05", "arendehantering", create("F-AMMR-39", "S-REG", _refs(p, "ANSVARSBEDOMNING", role="OUT")),
         "Fristen för framställan om övertagande startar (2 månader)"),
    ]
    if variant == "no_request":
        return Journey(p, "Överföring till ansvarig stat",
                       "Framställan skickas aldrig: Sverige blir ansvarigt", steps)
    steps += [
        (25, "11:00", "arendehantering", event("E-FRAMSTÄLLAN-SKICKAD"), "Framställan om övertagande skickas"),
        (50, "09:00", "arendehantering", event("S-GODT"), "Den andra staten godtar framställan"),
        (50, "09:05", "arendehantering", create("F-AMMR-42", "S-GODT", _refs(p, "ANSVARSBEDOMNING", role="OUT")),
         "Fristen för beslut om överföring startar (2 veckor)"),
        (50, "09:10", "arendehantering", create("F-AMMR-46", "S-GODT", _refs(p, "OVERFORA", flow, role="OUT")),
         "Fristen för överföring startar (6 månader)"),
    ]
    steps.append((70 if variant == "late_decision" else 58, "13:00", "arendehantering", event("E-ÖVERFÖRINGSBESLUT"),
                  "Beslut om överföring" + (" (för sent)" if variant == "late_decision" else "")))
    if variant == "absconded":
        steps += [
            (90, "08:00", "arendehantering", attribute("F-AMMR-46", "AVVIK"),
             "Personen har avvikit. Fristen kan förlängas till högst 3 år"),
            (95, "10:00", "arendehantering", event("S-UNDERR"), "Den ansvariga staten underrättas om avvikandet"),
        ]
    else:
        steps.append((100, "07:00", "arendehantering", event("E-ÖVERFÖRD"), "Personen överförs"))
    return Journey(p, "Överföring till ansvarig stat", "Framställan till en annan medlemsstat om att ta över ansvaret", steps)


def suspensive(variant: str) -> Journey:
    p = "DUBLIN-UT"
    steps = [
        (0, "09:00", "arendehantering", event("S-GODT"), "Den andra staten godtar framställan"),
        (0, "09:05", "arendehantering", create("F-AMMR-46", "S-GODT", _refs(p, "OVERFORA", "SUSPENSIV", role="OUT")),
         "Fristen för överföring startar (6 månader)"),
        (10, "10:00", "overklagande", attribute("F-AMMR-46", "SUSPBEG"),
         "Personen har överklagat och begärt suspensiv verkan. Överföringen skjuts upp"),
        (25, "14:00", "overklagande", event("H-DOMSUSP"), "Domstolen beslutar om suspensiv verkan"),
        (25, "14:05", "overklagande", attribute("F-AMMR-46", "SUSP"),
         "Domstolen beviljar suspensiv verkan. Fristen fryses"),
        (110, "11:00", "overklagande", event("S-SLUTBESL"), "Slutligt beslut om överklagandet: ny frist på 6 månader"),
    ]
    if variant == "transferred":
        steps.append((140, "07:00", "arendehantering", event("E-ÖVERFÖRD"), "Personen överförs"))
    return Journey("DUBLIN-SUSP", "Överföring med suspensiv verkan", "Domstolen beviljar suspensiv verkan", steps)


def detention(variant: str) -> Journey:
    if variant == "child":
        data = {"ground": "FG-09b", "applicant": False, "child": True, "security": True}
        steps = [
            (0, "08:00", "forvar", event("BH-VERKST", data=data),
             "Förvarsbeslut verkställs (barn i säkerhetsärende). Förvarsprocessen startar klockorna"),
            (25, "10:00", "forvar", event("BH-NYPRÖV"), "Ny prövning av förvaret"),
            (45, "08:00", "forvar", event("BH-FRIGIVEN"), "Barnet friges"),
            (60, "08:00", "forvar", event("BH-VERKST", data=data),
             "Nytt förvar. Den sammanlagda tiden fortsätter"),
        ]
        return Journey("FORVAR", "Förvar", "Förvarsbesluten styr förvarets klockor", steps)
    data = {"ground": "FG-03", "applicant": True, "child": False, "security": False}
    system = "forvar"
    steps = [
        (0, "08:00", system, event("BH-VERKST", data=data),
         "Förvarsbeslut verkställs. Förvarsprocessen startar klockorna"),
        (20, "09:00", "overklagande", event("BH-ÖVERKL", data={"applicant": True}), "Förvarsbeslutet överklagas"),
        (35, "11:00", "overklagande", event("BH-DOM"), "Domstolen avgör överklagandet"),
        (55, "10:00", "forvar", event("BH-NYPRÖV"), "Ny prövning av förvaret"),
    ]
    if variant in ("released", "prison"):
        steps.append((110, "08:00", system, event("BH-FRIGIVEN"), "Personen friges"))
    return Journey("FORVAR", "Förvar", "Förvarsbesluten styr förvarets klockor", steps)


def border(variant: str) -> Journey:
    p = "GRANSFORF"
    steps = [
        (0, "09:00", "arendehantering", event("S-REG"), "Ansökan registreras vid gränsen"),
        (0, "09:05", "arendehantering", create("F-APR-51-2", "S-REG", _refs(p, "GRANSPROVNING")),
         "Gränsförfarandet startar (12 veckor)"),
        (2, "10:00", "arendehantering", event("S-INL"), "Ansökan lämnas in"),
    ]
    if variant == "vulnerable":
        steps.append((20, "13:00", "arendehantering", attribute("F-APR-51-2", "SÅRBAR"),
                      "Särskilda behov som inte kan tillgodoses: ordinarie prövning tar vid"))
    else:
        steps += [
            (70, "10:00", "arendehantering", event("S-EJSTANNA"), "Avslag. Rätten att stanna kvar upphör"),
            (70, "10:05", "arendehantering", create("F-RET-4-2", "S-EJSTANNA", _refs(p, "AVLAGSNA")),
             "Gränsförfarandet för återvändande startar (12 veckor)"),
        ]
    return Journey(p, "Gränsförfarande", "Prövning vid gränsen", steps)


# individual number, journey, variant, start (days before START_NOW)
INDIVIDUALS = [
    ("IND-0001", screening, "ok", 6),
    ("IND-0002", screening, "late_eurodac", 8),
    ("IND-0003", screening, "ok", 20),
    ("IND-0004", screening, "no_decision", 210),
    ("IND-0005", asylum, "extended", 130),
    ("IND-0006", asylum, "extended_decided", 270),
    ("IND-0007", asylum, "plain", 178),
    ("IND-0008", dublin, "normal", 30),
    ("IND-0009", dublin, "normal", 55),
    ("IND-0010", dublin, "normal", 120),
    ("IND-0011", dublin, "absconded", 100),
    ("IND-0012", dublin, "late_decision", 75),
    ("IND-0013", suspensive, "pending", 60),
    ("IND-0014", suspensive, "transferred", 150),
    ("IND-0015", detention, "adult", 45),
    ("IND-0016", detention, "released", 120),
    ("IND-0017", detention, "child", 50),
    ("IND-0018", border, "vulnerable", 30),
    ("IND-0019", border, "return", 90),
    ("IND-0020", dublin, "no_request", 70),
]


def _at(t0: datetime, day: int, hhmm: str) -> datetime:
    h, m = (int(x) for x in hhmm.split(":"))
    return datetime.combine((t0 + timedelta(days=day)).date(), time(h, m))


def plan() -> tuple[list[Step], dict]:
    """Every step for every individual, in time order, and a description per individual."""
    steps: list[Step] = []
    people: dict[str, dict] = {}
    for nr, fn, variant, days_before in INDIVIDUALS:
        j = fn(variant)
        t0 = START_NOW - timedelta(days=days_before)
        people[nr] = {"id": nr, "journey": j.id, "journey_name": j.name, "variant": variant,
                      "description": j.description, "start": _at(t0, 0, "00:00")}
        for day, hhmm, client, cmd, text in j.steps:
            cmd = dict(cmd)
            if isinstance(cmd.get("occurred"), str) and cmd["occurred"].startswith("__d"):
                d, hm = cmd["occurred"][3:].split(" ")
                cmd["occurred"] = _at(t0, int(d), hm).isoformat(sep=" ")
            steps.append(Step(_at(t0, day, hhmm), nr, client, cmd, text, j.id))
    steps.sort(key=lambda s: (s.at, s.individual))
    return steps, people
