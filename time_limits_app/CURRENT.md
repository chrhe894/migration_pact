# Nuläge: tidsfristtjänsten (time_limits_app)

Senast uppdaterad 2026-09-18. Läs den här filen först när arbetet fortsätter.

**Viktigt:** mappen `time_limits_app/` är ignorerad i git (rad 8 i rotens `.gitignore`), eftersom repot är publikt. Ingenting här är versionshanterat. Ta en kopia (till exempel en zip) innan större ändringar.

---

## Status i korthet

| Del | Status |
|-----|--------|
| Motor, konfiguration, kommandon | Klart |
| Tjänstelager med SQLite: behörighet, idempotens, lås, uppspelning, outbox, `tick`, externa id | Klart |
| Stöd för gränssnitt: kataloger med texter, `catalog`, egna mallar med versioner, utökad sökning | Klart |
| Testfall: 33 testfall och exempel, 59 körningar, 567 kontroller. 96 av 112 krav kontrolleras automatiskt | Alla går igenom |
| Dokumentation: översikt, krav, UI-krav, design, testfall, diagram | Aktuell |
| HTTP-API, inloggning, schemaläggare, webhooks, PostgreSQL | Inte byggt |
| Gränssnitt | Inte byggt. Kraven finns i `docs/ui-krav.md` |
| Demo: webbgränssnitt med 20 individer och anslutna interna system (`py -m prototype`) | Klar för att visa och pröva krav |
| Statistik: händelser, direktdata, läget nu, historik, nyckeltal, dygnsräkning, pseudonymer | Klart |

Konfiguration: version `2026.12.1`, 1 jurisdiktion (SE), 3 beräkningsregler, 44 mallar (35 EU-pakten + 9 förvar), 1 process, 6 klientsystem, språk sv och en.

---

## Flytt och avgränsning

Python-koden (`time_limits/`, `tools/`, `prototype/`, `pyproject.toml`, `requirements.txt`) ligger nu i `others/time_limits_python/` som referens. `config/`, `tests/`, `examples/` och `docs/` ligger kvar här. Kör `py -m time_limits test --quiet` och `py tools/gen_testfall.py --check` från `others/time_limits_python/`. Skärmbilderna ligger i `ux/`. Flera länder och språkstöd är borttagna ur kraven: tjänsten är till för Sverige och använder svenska texter, men konfigurationen är kvar eftersom framtidens ärendesystem inte är kända. Python-koden har fortfarande språk- och jurisdiktionsstöd, men det styr inga krav.

## Ny arkitektur (Node, händelser via Eventströmmar)

Beslutat: bygga om i Node. Skiss: `docs/diagrams/arkitektur.pu`. Handläggningsstöd skickar händelser till Eventströmmar, Tidsfrist-service prenumererar. Nya krav INT-01 till INT-23 i `docs/krav.md` avsnitt 9b, design i `docs/design.md` avsnitt 10.8. Avsnitt 9 och 10.1–10.7 beskriver det gamla REST-upplägget och ligger kvar tills de nya kraven är prövade. Öppet: händelseformatet, leveransgarantier, SYG:s kontroll, id-koppling gammalt/nytt ärendesystem, krisberedskap, Camunda.

## Senast gjort: prototyp

Användaren ville kunna skapa frister, se dem i en lista, och ha 20 individer i olika faser som matas av låtsade processer. Syftet är att visa hur en riktig realisering kan se ut, och att förenkla krav- och designarbete. Bilderna kan användas som inspiration.

Byggt i `prototype/` (bara standardbiblioteket, lyssnar på 127.0.0.1):

- `journeys.py`: fyra låtsassystem (polisen, Migrationsverket, domstolarna, Kriminalvården) och förlopp för IND-0001–IND-0020. Planen är deterministisk. Startdag 15 mars 2027.
- `sim.py`: tjänsten med SQLite (`prototype/prototype.db`), simulerad klocka, körning dag för dag med `daily_rollup`, notiser till en låtsad uppgiftslista, förhandsvisning utan att spara (`Demo.preview`).
- `web.py`, `ui.py`: sidorna översikt, frister, individer, individ (tidslinje, beräkning, historik, formulär med förhandsvisning), ny frist (med provräkning), mallar och ny mall, statistik, låtsassystem, om. JSON under `/api/...`.
- `prototype/config/`: egen `settings.yaml` som använder den riktiga konfigurationen, och egna `clients.yaml` och `catalogs.yaml` (påhittade aktiviteter och flöden).
- Skärmbilder i `ux/` (tagna med Edge i bakgrunden).

Demoläge (senare ändring): de anslutna systemen är interna (Mottagning, Ärendehantering, Överklagande, Förvar, Statistik, Handläggare) i stället för polisen, domstolarna och Kriminalvården. Gränssnittet har inga texter om låtsasdata eller "skulle kunna", och visar inga planerade händelser. Sidorna heter Anslutna system och Om.

Möjliga nästa steg: förhandsvisning som metod i `Service`, inloggning och roller, fler förlopp (mottagande, återvändande, ansvarskompensation), ett riktigt gränssnitt mot ett HTTP-API.

---

## Tidigare: statistik

Användarens svar: uppföljning och EU-rapportering sköts av en annan programvara som frågar tjänsten efter både direktdata och historik. Statistiken ska kunna användas både i gränssnittet och i ett datalager. En gång per dygn räcker.

Byggt:

- `time_limits/statistics.py`: härleder statistikhändelser ur skillnaden mellan två ögonblicksbilder (i första hand motorns logg, så att alla steg kommer med), läget nu, nyckeltal (definitioner version `stats-1`), pseudonymer och dolda små antal.
- Tabellerna `stat_events` (läggs bara till i, två tider per rad) och `stat_daily` i `store.py`. Händelserna skrivs i `Service._save`, i samma transaktion som kommandot.
- `Service`: `stats_deadlines`, `stats_current`, `stats_events` (markör `after_id`), `stats_kpis` (med `as_of`), `daily_rollup` (kör `tick` först), `stats_daily`, `rebuild_statistics`.
- Klienten `statistics-system` med rätten `statistics`. Inställningar i `settings.yaml` under `statistics` (`pseudonymize`, `salt_env`, `min_count`). Saltet läses från miljövariabeln `TIME_LIMITS_STATS_SALT`.
- Krav STA-01–12 i `docs/krav.md` (avsnitt 8d), design i `docs/design.md` avsnitt 10.7, UI-60–63 i `docs/ui-krav.md`.
- Testfall TC-STA-01 och TC-STA-02. Varje körning i tjänsteläget kontrollerar också att statistiken blir identisk när den byggs om från kommandologgen.

Möjliga nästa steg: HTTP-API (`GET /statistics/...`), export till datalager (STA-12), nyckeltal räknade i PostgreSQL.

---

## Gjort nyligen (i ordning)

1. **Generell och konfigurationsstyrd motor.** Engelska nycklar, texter på sv och en, jurisdiktioner med helgdagsregler, beräkningsregler som konfiguration, referenstyper, SQLite och tjänstelager.
2. **Ansvarskompensation** (AMMR 63, 69, Kris 9). Kunskapsbasen rättad (frivilligt och obligatoriskt spår). Nya mallar `F-AMMR-69-2` (30 dagar) och `F-AMMR-63-5` (så snart som möjligt, internt mål 30 dagar, eget val). Fristmodellen fick fältet `tidsangivelse` för frister utan fast längd.
3. **Testfall** med spårbarhet mot kraven: `tests/`, `tests/coverage.yaml`, `tools/gen_testfall.py` som skriver `docs/testfall.md`.
4. **Översikt** för utvecklare och arkitekter: `docs/oversikt.md` med diagrammet `oversikt.pu`.
5. **Stöd för gränssnitt och UI-krav:**
    - `config/catalogs.yaml`: id med texter för processlistor (strikt), roller (strikt), aktiviteter och flöden (tomma och öppna, okända id godtas och markeras).
    - Referenstyperna `event_start` och `event_end` togs bort. Händelse start och stopp är mallens `start` och `stop`.
    - Mallar har `description` (beskrivande text). Kortnamn är `name`.
    - `Service.catalog`, `templates`, `save_template`, `publish_template`, `retire_template`. Klienten `time-limits-ui` har `manage_templates`.
    - En frist från en lagrad mall sparar `template_version`. Motorn slår upp mallen som `id@version`.
    - Ögonblicksbilden har `labels` med text för varje referens, kod och attribut (null = okänt id).
    - `Service.find` söker också på text, nivå, egenskap och slutdatum.
    - `docs/ui-krav.md`: 45 krav, arbetsdefinitioner av begreppen, mappning från användarens fält, skisser `ui-fristlista.pu` och `ui-mallredigerare.pu`.
    - Nya testfall TC-UIS-01 och TC-UIS-02. Nya krav GEN-10, GEN-11, UIS-01–05 och öppen fråga ÖF-18.

Ändringar i kunskapsbasen samtidigt (utanför appen): krisraderna K2–K7 och nya K10 (Kris 12.4) på arbetssidan är märkta per "annan stat i kris" och "Sverige i kris". Sidan "Fristmodell med åtgärdsattribut" är dold (inte i menyn, sökningen eller taggarna). Återställningen beskrivs i `scripts/gen-fristmodell.py`.

---

## Öppna frågor att komma ihåg

| Fråga | Var |
|-------|-----|
| Definitioner av processlista, processteg, aktivitet, flöde, händelse, åtgärd (användaren ska definiera) | ÖF-18, `docs/ui-krav.md` avsnitt 3 |
| Uppspelning med den konfiguration ärendet skapades med | ÖF-16. Löst för mallar som skapas i tjänsten |
| Villkoret i AMMR 63.8 c (fristen i 39.1 får inte ha löpt ut) kontrolleras inte av motorn | ÖF-17 |
| Uppspelning i den ordning sakerna inträffade | ÖF-13, API-09 |
| Övriga | `docs/krav.md` avsnitt 11 |

---

## Komma igång igen

```bash
cd others/time_limits_python
py -m time_limits test --quiet          # alla testfall, ska ge "59 of 59 runs pass"
py tools/gen_testfall.py --check        # testfall.md aktuell och alla krav täckta
py tools/import_fristmodell.py --check  # ramverksfilen aktuell mot fristmodellen
py -m time_limits config                # konfigurationen och dess version
```

- I senaste sessionen pekade `python` på Microsoft Store-alias, så kommandona kördes med `py`. Testernas `run`-steg använder samma tolk som körs, så båda fungerar.
- Ändras fristmodellen (`docs/shared/time-limits/data/fristmodell.yaml`): kör `py scripts/gen-fristmodell.py` i repots rot och sedan `py tools/import_fristmodell.py` i `others/time_limits_python/`.
- Diagram: `java -jar ../../../plantuml.jar -tsvg x.pu` i `docs/diagrams/`.
- Bygg kunskapsbasen i repots rot (referenserna kopieras in tillfälligt och tas bort efteråt):

  ```bash
  rm -rf docs/references && cp -r references docs/references && py -m mkdocs build
  find site -path '*time_limits_app*' | wc -l     # ska ge 0: appen publiceras inte
  rm -rf site docs/references && git checkout -- docs/references
  ```

## Var saker finns

| Fil | Innehåll |
|-----|----------|
| `docs/oversikt.md` | Börja här: vad tjänsten är och hur den är byggd |
| `docs/krav.md` | Alla krav och öppna frågor |
| `docs/ui-krav.md` | Krav på gränssnittet |
| `docs/design.md` | Detaljerad design |
| `docs/testfall.md` | Testfallen (genererad) |
| `README.md` | Mappar, kommandon, användning från Python |
