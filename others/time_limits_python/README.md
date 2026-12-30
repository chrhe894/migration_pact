# Tidsfristmotor och tidsfristtjänst (time_limits_app)

En generell motor för tidsfrister. Den räknar fram slutpunkter enligt beräkningsregler, hanterar förlängning, förkortning, frysning, uppskjutande, förfarandebyte och sammanräkning, och tar emot händelser från processer som förvar. Ett tjänstelager lagrar ärenden i en databas och lämnar varningar och följder till andra system.

Motorn innehåller inget som är knutet till ett land eller en rättsakt. Kalender, beräkningsregler, följdkategorier, mallar, processer, referenstyper, klientsystem och texter är konfiguration i [`config/`](config/). Det som finns nu är EU:s migrationspakt och Sverige.

Koden är den första versionen i Python och ligger här som referens. Krav, design, konfiguration, testfall och skärmbilder finns i [`time_limits_app/`](../../time_limits_app/README.md). Koden läser konfigurationen, testfallen och exemplen därifrån (`TIME_LIMITS_APP_DIR` byter mapp). Kör kommandona nedan från den här mappen.

## Innehåll

| Mapp | Innehåll |
|------|----------|
| [`docs/oversikt.md`](docs/oversikt.md) | **Börja här.** Översikt för utvecklare och arkitekter |
| [`docs/krav.md`](docs/krav.md) | Krav med källor och öppna frågor |
| [`docs/ui-krav.md`](docs/ui-krav.md) | Krav på ett gränssnitt, med skisser |
| [`docs/design.md`](docs/design.md) | Design: konfiguration, modell, kedjor, beräkning, åtgärder, händelser, språk, lagring och tjänst |
| `docs/diagrams/` | Moduler, aktivitet, kedja, statusar, komponenter och sekvens (PlantUML och SVG) |
| `config/settings.yaml` | Version, standardvärden, fillistor och varningsgränser |
| `config/jurisdictions/` | Kalender, tidszon och nationell beräkningsregel per land (nu `se.yaml`) |
| `config/frameworks/eu-pact/` | EU-paktens regler, koder och mallar. `time_limits.yaml` byggs från fristmodellen och `overrides.yaml` |
| `config/processes/detention.yaml` | Förvar som händelsestyrd process |
| `config/reference_types.yaml` | Identiteter en frist kan kopplas till: processlista, aktivitet, flöde, roll |
| `config/catalogs.yaml` | Id:n för referenserna, med texter |
| `config/consequence_categories.yaml` | Följdkategorier och vad de innebär |
| `config/clients.yaml` | Klientsystem och vad de får göra |
| `config/labels/` | Texter och meddelanden på svenska och engelska |
| `time_limits/` | Koden (Python 3.10 eller senare) |
| `tools/import_fristmodell.py` | Bygger `time_limits.yaml` från fristmodellen i dokumentationen |
| [`examples/`](examples/README.md) | Scenarier som visar och kontrollerar beteendet |
| [`prototype/`](prototype/README.md) | Lokal webbprototyp med 20 påhittade individer och låtsassystem: `py -m prototype` |
| [`tests/`](tests/README.md) | Testfall med spårbarhet mot kraven. Dokumenterade i [`docs/testfall.md`](docs/testfall.md) |
| `tools/gen_testfall.py` | Skriver `docs/testfall.md` från testfallen och kraven |

Statistiken (läget nu, historik, nyckeltal, dygnsräkning) beskrivs i [design, avsnitt 10.7](docs/design.md). Sätt miljövariabeln `TIME_LIMITS_STATS_SALT` till ett hemligt värde i drift, annars används ett utvecklingssalt för pseudonymerna.

Varje frist har en **status** (var den är i livscykeln), en **bevakningsnivå** (`NORMAL`, `WARNING`, `EXPIRED`) och en **egenskap** (`NORMAL`, `EXTENDED`, `SHORTENED`, `FROZEN`, `POSTPONED`, `OPEN_ENDED`). Koderna är engelska. De visas på svenska eller engelska. Varningen ges när en konfigurerbar tid återstår, till exempel 7 dagar (`warnings` i `settings.yaml`).

## Kom igång

```bash
cd others/time_limits_python
pip install -r requirements.txt
python -m time_limits demo --quiet               # alla exempel direkt i motorn
python -m time_limits demo --quiet --service     # alla exempel genom tjänsten och SQLite
python -m time_limits service-demo               # behörighet, dubblettskydd, tick och outbox
python -m prototype                              # webbprototyp på http://127.0.0.1:8080/
python -m time_limits test --quiet               # alla testfall och exempel, direkt och genom tjänsten
python tools/gen_testfall.py --check             # testfall.md är aktuell och alla krav har täckning
```

Kommandon:

```bash
python -m time_limits config                                   # kontrollera konfigurationen
python -m time_limits calc "2026-10-02 10:00" "3 days" --rule EU_1182
python -m time_limits holidays 2027 --kinds public,eve
python -m time_limits templates --act AMMR
python -m time_limits template F-AMMR-46
python -m time_limits --lang en run examples/03_suspensiv_verkan.yaml
```

Ändras fristmodellen i dokumentationen (`docs/shared/time-limits/data/fristmodell.yaml`) byggs ramverksfilen om:

```bash
python tools/import_fristmodell.py           # skriv config/frameworks/eu-pact/time_limits.yaml
python tools/import_fristmodell.py --check   # fel om filen inte är aktuell
```

## Användning från Python

Motorn direkt:

```python
from datetime import datetime
from time_limits import Engine, load_config

e = Engine(load_config(), language="sv")
e.create("F-AMMR-46", "A-1", start_at=datetime(2027, 3, 1, 9), start_code="S-GODT",
         references={"flow_start": "DUBLIN-17"})
e.apply_attribute("F-AMMR-46", "AVVIK", at=datetime(2027, 5, 10), case_id="A-1")
e.record_event("S-UNDERR", datetime(2027, 5, 15, 10), "A-1")

d = e.resolve("F-AMMR-46", "A-1")
print(d.name, d.end_at)              # Överföring [AVVIK från S-UNDERR] 2030-05-15 23:59:59
print(e.level(d), e.flags(d))        # bevakningsnivå och egenskap

e.advance(datetime(2030, 6, 1))
for o in e.outcomes:
    print(o.at, o.category, e.text(o.text))   # text per språk
snapshot = e.snapshot("en")          # JSON-klart tillstånd med engelska texter
```

Genom tjänsten:

```python
from time_limits import Service, SqliteStore

svc = Service(SqliteStore("time_limits.db"))
svc.execute("mv-case-system", "A-1",
            {"type": "create", "at": "2027-03-01 09:00", "template": "F-AMMR-46", "start_code": "S-GODT"},
            idempotency_key="A-1:create:F-AMMR-46")
svc.execute("police", "A-1", {"type": "event", "at": "2027-03-10 13:00", "code": "S-OMHÄND",
                              "occurred": "2027-03-06 09:00"})
svc.tick("2027-08-26 10:00")                     # varningar och följder som är på tur
svc.subscribe("mv-case-system", "https://…/hooks")
svc.dispatch(lambda subscription, message: print(message["payload"]["text"]))
case = svc.get_case("A-1", language="en")
```

## Begränsningar

- HTTP-API, autentisering och schemaläggare är inte byggda. Tjänstelagret (`Service`) är det som API:et ska anropa.
- Lagringen är SQLite. PostgreSQL ska implementera samma gränssnitt.
- Ett ärende spelas upp med den aktuella konfigurationen, inte den det skapades med (ÖF-16).
- Lagen (1930:173) om beräkning av lagstadgad tid finns inte i repot. Frister i utlänningslagen räknas med en regel som inte är kontrollerad mot källtext.
- Timfrister räknas som förfluten tid över sommartid bara om paketet `tzdata` finns. Annars används väggklocka.
- Förvarsprocessen har bara ett urval av förvarsgrunderna.
- Fristmodellen har bara svenska texter, så EU-paktens mallnamn visas på svenska även på engelska.
- Se öppna frågor i [krav.md](docs/krav.md), avsnitt 11.
