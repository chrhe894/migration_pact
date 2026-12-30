# Design: tidsfristmotor och tidsfristtjänst

En kortare introduktion finns i [oversikt.md](oversikt.md). Kraven finns i [krav.md](krav.md). Här beskrivs hur motorn är byggd och varför, hur den styrs av konfiguration, och hur tjänsten runt den lagrar ärenden och lämnar meddelanden till andra system (avsnitt 10).

**Diagram:**

| Diagram | Avsnitt | Källa |
|---------|---------|-------|
| Tjänsten i korthet | [oversikt.md](oversikt.md) | [`oversikt.pu`](diagrams/oversikt.pu) |
| Moduler och dataflöde | 1 | [`moduler.pu`](diagrams/moduler.pu) |
| Aktivitetsdiagram: hantering av en tidsfrist | 3 | [`frist-aktivitet.pu`](diagrams/frist-aktivitet.pu) |
| Kedja av frister | 3 | [`kedja.pu`](diagrams/kedja.pu) |
| Tillståndsdiagram: statusar för en frist | 3 | [`status.pu`](diagrams/status.pu) |
| Komponenter: tjänsten och dess klienter | 10 | [`tjanst-komponenter.pu`](diagrams/tjanst-komponenter.pu) |
| Sekvensdiagram: polisens screening i efterhand och en varning | 10 | [`api-sekvens.pu`](diagrams/api-sekvens.pu) |

SVG-filerna skapas med `java -jar ../../../plantuml.jar -tsvg *.pu` i mappen `docs/diagrams/`.

---

## 1. Översikt

![Moduler och dataflöde](diagrams/moduler.svg)

Källa: [`moduler.pu`](diagrams/moduler.pu)

| Komponent | Ansvar |
|-----------|--------|
| Konfiguration | Läser och kontrollerar konfigurationen. Räknar fram konfigurationsversionen |
| Längd | Värde och enhet (`hours`, `days`, `working_days`, `weeks`, `months`, `years`). Jämförelse och summa i jämförbara enheter |
| Kalender | Sveriges veckoslut, helgdagar från regler och arbetsdagar |
| Beräkningsregler | Beräkningsregler (`CalcRule`) och beräkning av slutet, som förklarar stegen |
| Texter | Texter. Meddelanden som kod och parametrar (`Msg`) |
| Datamodell | Mallar, åtgärder, frister, händelser, följder, logg. Engelska koder |
| Mallar | Läser mallar och åtgärder ur YAML |
| Motorn | Skapar frister, tar emot händelser och attribut, flyttar tiden och skapar följder |
| Räknare | `Counter`: sammanlagd tid över flera perioder |
| Processer | Processer som lyssnar på händelser, till exempel förvar |
| Kommandon | Det enda sättet att ändra ett ärende. Används av tjänsten och av scenarierna |
| Lagring | Kommandologg, ärenden, outbox, prenumerationer, externa id (SQLite i Python-versionen) |
| Tjänstelager | Behörighet, dubblettskydd, lås, uppspelning, schemaläggning och utskick |
| Statistik | Statistikhändelser, läget nu, nyckeltal, pseudonymer och dolda små antal |
| Beskrivning för gränssnitt | Beskriver mallar, koder och kataloger med texter för ett gränssnitt (`catalog`) |
| Scenarier | Kör scenarier från YAML, direkt eller genom tjänsten, och kontrollerar resultaten |
| Kommandorad | Kommandorad, också `test` som kör testfallen |
| Verktyg: ramverksfil | Bygger EU-paktens ramverksfil från fristmodellen i dokumentationen |
| Verktyg: testdokument | Skriver [testfall.md](testfall.md) från testfallen och kraven |
Motorn har inga beroenden utöver PyYAML. Lagringen använder `sqlite3` i standardbiblioteket. Tidszonsdata (`tzdata`) behövs för att timfrister ska räknas som förfluten tid över sommartid på Windows.

---

## 1b. Konfiguration

All kunskap om länder, rättsakter och klientsystem finns i `config/`. Motorn har inga sådana koder i koden.

```
config/
  settings.yaml                         version, standardvärden, fillistor, varningsgränser
  jurisdictions/se.yaml                 Sverige: tidszon, veckoslut, helgdagar, SE_STATUTORY
  frameworks/eu-pact/
    overrides.yaml                      kompletteringar till fristmodellen (handskriven)
    time_limits.yaml                    regler, koder och 33 mallar (genererad)
  processes/detention.yaml              förvar: mallar, räknare och händelseregler
  reference_types.yaml                  identiteter en frist kan kopplas till
  catalogs.yaml                         id:n för referenserna med texter (processlistor, aktiviteter, flöden, roller)
  consequence_categories.yaml           vad som händer när en frist passeras
  clients.yaml                          klientsystem och vad de får göra
  labels/sv.yaml, labels/en.yaml        texter och meddelanden per språk
```

| Fil | Innehåll | Ändras när |
|-----|----------|-----------|
| `settings.yaml` | `version`, `default_jurisdiction`, `default_language`, `languages`, `adhoc_rule`, fillistor, `warnings` (`default`, `by_unit`) | Nytt land, ramverk, process eller språk |
| Jurisdiktion | `id`, `name`, `timezone`, `weekend`, `holidays` (regler med `kind`), `national_rule`, `calculation_rules` | Ett land tillkommer eller ändrar helgdagar |
| Ramverk | `framework`, `name`, `calculation_rules`, `codes` (`start_points`, `events`, `attributes`), `templates` | En rättsakt ändras |
| Process | `process`, `name`, `jurisdiction`, `rule`, `references`, `codes`, `templates`, `counters`, `handlers` | En process ändras |
| Referenstyper | `reference_types` (`catalog` och `strict`, eller `values`, `required`, `label`) | En ny sorts koppling behövs |
| Kataloger | `catalogs`: per katalog `label` och `entries` med `label`, `description`, `parent`, `retired` | Ett id läggs till eller får ny text |
| Följdkategorier | `categories` med `keeps_open`, `hard_limit` och `label` | En ny följd behövs |
| Klienter | `templates`, `events`, `attributes` och `cases` som mönster (`*`, `?`). `adhoc` tillåter frister on demand | Ett system tillkommer eller får nya rättigheter |
| Texter | `units`, `weekdays`, `status`, `level`, `flag`, `kind`, `action_type`, `mode`, `trigger`, `messages` | Ett språk tillkommer |

**Ett nytt land** kräver en jurisdiktionsfil med helgdagar och eventuellt en nationell beräkningsregel. Helgdagsreglerna är `fixed` (månad, dag), `easter` och `orthodox_easter` (förskjutning i dagar), `weekday_in_range` (till exempel midsommardagen: lördagen 20–26 juni), `nth_weekday` (till exempel sista måndagen i maj) och `dates` (uttryckliga datum, för helgdagar som följer en månkalender). Varje helgdag har ett slag. Beräkningsregeln anger vilka slag som inte är arbetsdagar (`holiday_kinds`), så att aftnar kan räknas som helgdag i svensk lagstadgad tid men inte enligt EU-reglerna.

**Regeln `NATIONAL`** i en mall betyder jurisdiktionens `national_rule`. Mottagandedirektivets frister har den regeln, eftersom direktivet genomförs i nationell rätt. I Sverige blir det `SE_STATUTORY`.

**Fristmodellen är källan.** EU-paktens mallar finns i `docs/shared/time-limits/data/fristmodell.yaml`, med svenska nycklar. Ett verktyg översätter modellen till engelska nycklar, lägger till kompletteringarna i `overrides.yaml` (följdkategori, stopphändelser, `on_expiry`, varningsgräns, regel per akt, domäner) och skriver `time_limits.yaml`. Med `--check` avslutas verktyget med fel om filen inte är aktuell. Processens svenska namn (till exempel `Ansvar`) blir referenserna `domain_start` och `domain_end` (till exempel `RESPONSIBILITY`).

**Kontroll vid inläsning.** `load_config` ger fel för okända nycklar i mallar och åtgärder, okända regler, kategorier, jurisdiktioner, målmallar, räknare och statusar, och för referenser som inte är tillåtna. Koder utan beskrivning ger en notering.

**Version.** `config_version` är `version` i `settings.yaml` plus de första tolv tecknen i en SHA-256 över alla inlästa filer, till exempel `2026.12.1+eaf2074aaa61`. Ärendet sparar versionen (avsnitt 10).

---

## 2. Begrepp

| Begrepp | Betydelse |
|---------|-----------|
| **Mall** (`Template`) | Beskrivning av en frist: längd, startpunkter, beräkningsregel, följd, stopphändelser, referenser och åtgärdsmeny |
| **Frist** (`Deadline`) | En frist i ett ärende, med start, slut, status, attribut, referenser och historik |
| **Jurisdiktion** | Kalender och tidszon som fristen räknas i |
| **Startpunkt** | Händelse som en frist räknas från, till exempel `S-GODT` |
| **Stopphändelse** | Händelse som uppfyller fristen, till exempel `E-ÖVERFÖRD` |
| **Åtgärdsattribut** | Skäl till att en frist ändras, till exempel `AVVIK` eller `SUSP` |
| **Åtgärd** (`ActionSpec`) | Vad som händer med fristen när attributen är aktiva |
| **Följd** (`Outcome`) | Vad som händer när fristen passeras, med en kategori ur konfigurationen |
| **Referens** | Koppling från en frist till en identitet utanför motorn: process, flöde, aktivitet, händelse, roll |
| **Kedja** | En ordinarie frist och de frister som ersätter eller förkortar den |
| **Räknare** (`Counter`) | Summerar tid över flera perioder mot ett tak |
| **Process** | Regler för vad som händer när en händelse inträffar |
| **Kommando** | En ändring av ett ärende: skapa, attribut, händelse eller flytta klockan |

---

## 3. Kedjor: ordinarie, ny frist och förkortad frist

### Aktivitetsdiagram

Diagrammet visar vad som händer med en frist från att den skapas tills den är avslutad. Varje händelse, åtgärdsattribut och tidpunkt leder till en av grenarna.

![Aktivitetsdiagram: hantering av en tidsfrist](diagrams/frist-aktivitet.svg)

Källa: [`frist-aktivitet.pu`](diagrams/frist-aktivitet.pu)

Principen: **en förlängning med ny startpunkt är en ny frist.** Motorn håller ihop fristerna i en kedja.

![Kedja av frister: exempel med överföringsfristen](diagrams/kedja.svg)

Källa: [`kedja.pu`](diagrams/kedja.pu)

| Typ (`kind`) | När | Föregångaren | När den nya passeras |
|-----|-----|--------------|----------------------|
| Ändring på plats | Ingen ny startpunkt och ingen återgång | Längd och slut ändras. Historiken visar före och efter | Fristens följd |
| `SUCCESSOR` (ny frist) | Åtgärden har en ny startpunkt | Löper tills den nya startar (förlängning) eller fryses (frysning). Blir `SUPERSEDED` när den nya startar | Fristens följd |
| `BRANCH` (förkortad) | Åtgärden har återgång | `SHADOWED` så länge den förkortade löper | Åtgärdens följd (till exempel frigivning). Föregångaren gäller sedan igen |
| `REVIEW` (översyn) | Uppskjutande med översyn | Påverkas inte | Ingen följd angiven. Startas om av åtgärdens `review_event` |

Om föregångaren går ut innan den nya fristens startpunkt har inträffat avbryts den nya fristen (`CANCELLED`). Det fångar till exempel kravet att underrättelsen om avvikande ska skickas inom sexmånadersperioden (2025/2055 art. 28.3, exempel 02).

### Statusar

![Statusar för en frist](diagrams/status.svg)

Källa: [`status.pu`](diagrams/status.pu)

| Kod | Svensk text | Betydelse |
|-----|-------------|-----------|
| `PENDING` | VÄNTAR | Väntar på sin startpunkt |
| `RUNNING` | LÖPER | Löper |
| `FROZEN` | FRYST | En ny frist väntar på sin startpunkt |
| `SHADOWED` | SKUGGAD | En förkortad frist gäller tills vidare |
| `SUPERSEDED` | ERSATT | Ersatt av en ny frist |
| `MET`, `MET_LATE` | UPPFYLLD, UPPFYLLD_SENT | Uppfylld av en stopphändelse, i tid eller sent |
| `EXPIRED` | UTGÅNGEN | Passerad, följden har inträtt |
| `OVERDUE` | FÖRSENAD | Passerad, men skyldigheten kvarstår (`keeps_open`) |
| `CONSEQUENCE_PENDING` | FÖLJD_VILAR | Passerad, följden vilar till en händelse |
| `PROCEDURE_CHANGED` | BYTT_FÖRFARANDE | Ersatt av en frist i ett annat förfarande |
| `CANCELLED` | AVBRUTEN | Startpunkten kom inte i tid |
| `STOPPED` | STOPPAD | Stoppad av en process |

---

## 4. Beräkning
Den generella logiken finns som bild i kunskapsbasen: [Beräkning av tidsfrister](../../docs/shared/time-limits/diagrams/time_limits.puml). Bilden är förenklad och visar dagar, veckor, månader, flytt till arbetsdag och minst två arbetsdagar. Stegen nedan är motorns fullständiga beräkning. De omfattar också timmar, arbetsdagar som enhet, räkning bakåt och tillägg i annan enhet.

1. **Timmar:** start + n timmar som förfluten tid i jurisdiktionens tidszon. Med `hours_start: next_full_hour` börjar fristen vid nästa hela timme (1182/71 art. 3.1). Ingen flytt till arbetsdag.
2. **Arbetsdagar:** räkna arbetsdagar efter händelsedagen.
3. **Dagar, veckor, månader, år:** nominellt slut från händelsedagen. Månader och år ger samma datum, eller månadens sista dag.
4. **Bakåt:** nominellt slut bakåt. Ingen flytt.
5. **Flytt** (`roll: forward`): är slutet en dag i jurisdiktionens veckoslut eller en helgdag av ett slag i `holiday_kinds` flyttas det till nästa arbetsdag.
6. **Minsta antal arbetsdagar** (`min_working_days`): fristen förlängs tills den omfattar så många arbetsdagar.
7. Slutet är **dagens utgång** (23:59:59) för dagbaserade frister.

| Regel | Fil | Källa | `min_working_days` | `hours_start` | `holiday_kinds` | `verified` |
|-------|-----|-------|:---:|:---:|:---:|:---:|
| `EU_PACT` | ramverket | APR 73, AMMR 75, 2024/1349 art. 11 | 0 | `exact` | `public` | ja |
| `EU_1182` | ramverket | 1182/71 art. 3 | 2 | `next_full_hour` | `public` | ja (aftnar öppen fråga) |
| `SE_STATUTORY` | `se.yaml` | Lag (1930:173) | 0 | `exact` | `public`, `eve` | **nej**, lagen finns inte i repot |

Regel per akt anges i `overrides.yaml` (`rule_by_act`) och kan ändras per mall (`rule`). Frister on demand utan regel får `adhoc_rule` i `settings.yaml`.

**Tillägg i annan enhet** (till exempel 2 månader + 10 dagar i AMMR 51.5) räknas från det nominella slutet. Flytt till arbetsdag görs bara sist. Tillägg i samma eller jämförbar enhet läggs ihop till en längd och räknas från starten, så att 6 + 6 månader blir 12 månader från inlämnandet.

---

## 5. Åtgärder (`Engine.apply_attribute`)

### Val av åtgärd

1. Attributen läggs på kedjans **huvud** (den frist som löper) och på aktiva förkortade frister.
2. För varje frist väljs de åtgärder i mallen som innehåller något av de nya attributen och vars alla attribut är aktiva.
3. På huvudet hoppas åtgärder över som innehåller ett attribut som ägs av en förkortad frist. På en förkortad frist krävs att åtgärden innehåller dess attribut och minst ett till.
4. Den mest specifika åtgärden (flest attribut) väljs.

Exempel: personen är i förvar (`FÖRVAR`) och domstolen beviljar suspensiv verkan (`SUSP`). Huvudet väljer `SUSP` (6 månader från slutligt beslut, 46.1). Den förkortade fristen väljer `FÖRVAR + SUSP` (5 veckor från att den suspensiva verkan upphör, 45.3 b). Båda gäller, precis som i AMMR 45.4.

Om huvudet inte har startat sparas attributen och tillämpas vid start.

### Utförande

| Typ (`type`) och sätt (`mode`) | Vad motorn gör |
|--------------|----------------|
| `NO_EFFECT` | Avvisar med förklaring |
| `excludes` | Avvisar om ett uteslutet attribut är aktivt |
| `CONSEQUENCE_SUSPENDED` | Sätter `suspended_until`. Passeras fristen blir den `CONSEQUENCE_PENDING` tills händelsen |
| `POSTPONE` | Sätter `blocked_until`. Med längd: ny yttersta gräns. Med `review_every`: skapar en översynsfrist |
| `PROCEDURE_CHANGE` | Avslutar fristen och startar målmallens frist (`target_template`) |
| `UNTIL_EVENT` | Slutet tas bort och sätts när händelsen inträffar. Följden inträffar då |
| Återgång, frysning eller ny startpunkt | Skapar en ny frist i kedjan |
| `REPLACE`, `RESTART`, `BY_AGREEMENT` | Ny längd på plats |
| `ADD` | Ny längd = gammal + tillägg, eller ett tillägg i annan enhet |

**Tak och gemensamma tak.** Begärd längd får inte överstiga taket (`cap: true`). Tillägg med tak delar tak när de har samma typ, längd och källa. Det gör att grunderna i APR 35.5 (högt tryck, komplexitet, sökande ej fullgjort) tillsammans ger högst sex månader. Ett tillägg kan göras i steg upp till taket.

**Egen följd.** En åtgärd kan ha en egen följd och följdkategori. Förvar i AMMR 45 har följden "Personen ska friges (45.4)" med kategorin `CEASES`.

---

## 6. Händelser och tid (`Engine.record_event`, `Engine.advance`)

`advance(t)` behandlar alla löpande frister med slut före `t`, en i taget i tidsordning, tills inga fler finns. Det gör att kedjor fungerar: en frist som går ut kan skapa en händelse som startar en ny frist, som i sin tur kan gå ut före `t`.

`record_event(code, at, case_id)`:

1. `advance(at)`, om tiden inte är bakdaterad. Motorns klocka går aldrig bakåt.
2. Sparar händelsen.
3. Låter processerna reagera (starta, starta om, stoppa, räknare, nya händelser).
4. För varje frist i ärendet:
   - väntar fristen på koden: starta
   - koden är en stopphändelse: uppfylld, eller uppfylld sent
   - koden är en omstart: starta om från händelsen
   - koden avslutar ett uppskjutande eller en vilande följd
   - fristen gäller till koden: fristen slutar och följden inträffar

**Bakdaterade händelser och attribut.** Är tiden tidigare än motorns klocka flyttas klockan inte. Händelsen sparas med både när den inträffade och när den registrerades. Frister startar, uppfylls och startas om från tidpunkten då händelsen inträffade. Efteråt behandlar motorn alla frister som har passerats fram till klockan, så att följder får rätt datum. Visar en bakdaterad stopphändelse att en frist hölls, fast den redan har markerats som passerad, återkallas följden (`Outcome.retracted`). Har följden redan skapat en ny händelse loggas en varning, eftersom kedjan inte räknas om (ÖF-13). Exempel 12 visar polisens screening som Migrationsverket registrerar i efterhand.

En mall med `on_expiry` skapar en intern händelse vid fristens slut. Så kedjas tyst godkännande (`F-AMMR-40` → `S-GODT` → `F-AMMR-42` och `F-AMMR-46`) och utebliven ny prövning (`FV-K2` → `BH-FÖRFALLER` → `BH-FRIGIVEN`).

---

## 6b. Bevakning, nivå och egenskap

En frist har tre oberoende dimensioner:

| Dimension | Värden | Var |
|-----------|--------|-----|
| Status | Se avsnitt 3 | `Deadline.status` |
| Bevakningsnivå | `NORMAL`, `WARNING`, `EXPIRED` | `Engine.level(deadline, now)`, räknas fram |
| Egenskap | `NORMAL`, eller `EXTENDED`, `SHORTENED`, `FROZEN`, `POSTPONED`, `OPEN_ENDED` | `Deadline.flags`, `Engine.flags(deadline)` |

**Varningsgräns.** `Engine.threshold` väljer i ordningen fristens `warning`, mallens `warning`, `warnings.by_unit` för fristens enhet och `warnings.default` i `settings.yaml`. Ett scenario eller en tjänst kan ändra gränserna med `configure_warnings`.

**Varningstidpunkt** (`_warn_at`) räknas bakåt från slutet:

- timmar: slutet minus timmarna
- arbetsdagar: början av den dag då så många arbetsdagar återstår, slutdagen inräknad, i fristens kalender
- dagar, veckor, månader: slutet minus längden, och för dagbaserade frister från början av nästa dag. 7 dagar före en frist som slutar onsdag 23:59:59 ger varning torsdag veckan innan 00:00, så att sju hela dagar återstår
- aldrig före fristens start

**Varningen ges** i `advance`, i tidsordning tillsammans med utgångar. Den sparas i `Engine.notices` och loggas. Har mallen `on_warning` skapas en intern händelse. Räknas slutet om (`_recompute`) och den nya varningstiden ligger efter klockan kan varningen ges igen.

**Egenskaper** sätts av åtgärderna: förlängning ger `EXTENDED`, förkortning `SHORTENED`, frysning `FROZEN` (både på den frysta fristen och den nya), uppskjutande `POSTPONED` (tas bort när uppskjutandet upphör), och till händelse `OPEN_ENDED`. Ett uppskjutande med längre yttersta gräns ger också `EXTENDED`. En ny frist ärver egenskaperna från den frist den ersätter. En förkortad frist med återgång har bara `SHORTENED`.

---

## 6c. Språk och meddelanden

Motorn skriver aldrig fri text i loggen. Varje loggrad och historikrad sparas som en **kod och parametrar**, till exempel `deadline.met` med `{code: E-ÖVERFÖRD, name: Överföring}`, och som text på motorns språk. `snapshot(language)` visar texterna på valfritt konfigurerat språk. Parametrar formateras efter typ: tider som `YYYY-MM-DD HH:MM` (dagens slut som datum), längder med enhetens namn på språket, mängder av koder som `A+B`, statusar och kategorier med sina texter. Ett meddelande kan innehålla andra meddelanden (`Msg`, `Joined`), till exempel orsaken till en avvisning.

Mallnamn, följdtexter, krav och beskrivningar kan anges som en sträng eller per språk (`{sv: ..., en: ...}`). Saknas språket används det första som finns. Fristmodellen har bara svenska texter, så EU-paktens mallnamn visas på svenska även på engelska.

---

## 7. Sammanräkning (`Counter`)

En räknare har perioder och ett tak. Den förbrukade tiden är summan av perioderna. Mellanrummen räknas inte.

Taket i månader räknas med en **virtuell sammanhängande tidslinje:** den förbrukade tiden läggs före den pågående perioden, och taket räknas med kalendermånader från den virtuella starten. Exempel 09: 40 dagar i första perioden. Andra perioden börjar 1 maj 08:00. Virtuell start 22 mars 08:00. Tre månader från den är 22 juni 08:00. Texterna säger inte hur det ska räknas (ÖF-07).

Räknaren kan börja en ny period (`reset`, 2026/2280 art. 30.3 andra st.) och få ett högre tak (`extend_cap`, synnerliga skäl i UtlL 10:13).

---

## 8. YAML-format

### Mall (samma format i ramverk och processer)

```yaml
- id: F-AMMR-46
  name: {sv: Överföring, en: Transfer}  # eller en sträng
  act: AMMR
  source: AMMR art. 46.1
  duration: [6, months]                  # null = obestämd längd
  start: [S-GODT, S-BEKR]
  rule: EU_PACT                          # eller NATIONAL
  jurisdiction: SE                       # valfri, standard från settings.yaml
  consequence: {category: RESPONSIBILITY, text: {sv: "Ansvaret övergår (46.2)"}}
  stop: [E-ÖVERFÖRD]                     # valfri
  restart: [E-ÖVERSYN]                   # valfri
  on_expiry: S-GODT                      # valfri, händelse när fristen passeras
  on_warning: W-OVERFORING               # valfri, händelse när varningen ges
  warning: [1, months]                   # valfri, mallens varningsgräns
  target: [5, working_days]              # valfri, internt mål
  backward: false                        # valfri
  references: {domain_start: RESPONSIBILITY, domain_end: RESPONSIBILITY}
  actions:
    - attributes: [AVVIK]
      type: EXTEND           # SHORTEN FREEZE POSTPONE PROCEDURE_CHANGE CONSEQUENCE_SUSPENDED NO_EFFECT
      mode: REPLACE          # ADD RESTART UNTIL_EVENT BY_AGREEMENT NONE
      duration: [3, years]
      cap: true              # längden är ett tak ("högst")
      new_start: S-UNDERR
      until: H-KRISSLUT      # händelse för UNTIL_EVENT, uppskjutande och följd uteblir
      trigger: AUTHORITY     # DIRECT COURT COUNCIL OTHER_STATE AGREEMENT
      requirement: {sv: "Underrättelse inom sexmånadersperioden"}
      consequence: {category: CEASES, text: {sv: "Personen ska friges"}}   # egen följd
      reverts: false         # true: förkortad frist med återgång
      excludes: [KRIS]
      input_required: false  # längden anges vid tillämpningen
      review_every: [4, months]   # uppskjutande med översyn
      review_event: E-ÖVERSYN     # händelse som startar om översynen
      target_template: F-APR-35-4 # förfarandebyte
      source: AMMR 46.2
      unclear: {sv: "Det texten inte säger"}
```

### Process

En process har `templates`, `counters` och `handlers` (händelsekod → lista med operationer). Operationerna är `stop` (med `except` och `status`), `start` (med `if_missing`), `restart`, `start_or_restart`, `attribute` (med `target` och `requested`), `open`, `close`, `reset`, `extend_cap` (med `cap`) och `emit`. `when` ställer villkor på händelsens data, och `{fält}` i ett mönster hämtas från datan. Nyckeln heter `handlers` och inte `on`, eftersom YAML läser `on` som sant. Se [`config/processes/detention.yaml`](../config/processes/detention.yaml).

### Scenario och testfall

Se [`examples/README.md`](../examples/README.md) och [`tests/README.md`](../tests/README.md).

---

## 8b. Test

Testfallen är scenarier i YAML med ett id och de krav de kontrollerar (`covers`). De ligger i `tests/`, och exemplen i `examples/` är också testfall. Samma fil körs direkt i motorn och genom tjänsten med SQLite i minnet, så att varje testfall också kontrollerar att uppspelning från kommandologgen ger samma ärende. Testfall för tjänsten (behörighet, dubblettskydd, `tick`, outbox) körs bara i tjänsteläget. Kommandoraden testas med `run`-steg.

Ett verktyg skriver [testfall.md](testfall.md): en spårbarhetstabell från krav till testfall, en tabell över krav som kontrolleras manuellt eller inte är byggda, och varje testfall steg för steg. Med `--check` kontrollerar verktyget att dokumentet är aktuellt och att varje krav har täckning.

---

## 9. Möjliga nästa steg

- HTTP-API med FastAPI ovanpå `Service` (avsnitt 10.5), med autentisering och en schemaläggare som anropar `tick`.
- PostgreSQL-lagring med samma gränssnitt som `SqliteStore`.
- Uppspelning i den ordning sakerna inträffade (API-09).
- Spara gamla konfigurationsversioner, så att ett ärende kan spelas upp med den version det skapades med (ÖF-16).
- Fler processer: mottagande, återvändande (2026/2280), uppsikt och förstärkt uppsikt.
- Jurisdiktionsfiler för andra medlemsstater, för frister som löper i den andra staten (IN-fallen i ansvar och omfördelning).
- Engelska texter i fristmodellen.
- Köra testfallen och kontrollen av testdokumentet automatiskt vid varje ändring (CI).
- Automatisera de manuella kontrollerna i [testfall.md](testfall.md) när funktionerna byggs, till exempel samtidighet (API-06) och signerade webhooks (API-10).

---

## 10. Tjänst
> Arkitekturen är ändrad: händelser kommer via Eventströmmar. Se [10.8](#108-integration-med-eventstrommar-ny-arkitektur). Avsnitt 10.1 till 10.7 beskriver det tidigare upplägget.


Motorn körs som en tjänst som flera system anropar: handläggningsstöd som Handläggare, Ärendesystem, Mottagning, Förvar, Överklagande och Statistik. Motorn har ingen lagring. Tjänstelagret lägger till behörighet, dubblettskydd, lås, lagring, schemaläggning och utskick. HTTP-API:et är inte byggt.

### 10.1 Komponenter

![Komponenter: fristtjänsten och dess klienter](diagrams/tjanst-komponenter.svg)

Källa: [`tjanst-komponenter.pu`](diagrams/tjanst-komponenter.pu)

| Komponent | Ansvar | Byggd |
|-----------|--------|:-----:|
| API-gateway | Autentisering av klientsystem (OAuth2 klientuppgifter eller mTLS), begränsning av anrop | Nej |
| REST-API | JSON över HTTPS, beskrivet i OpenAPI. Tider i ISO 8601 med tidszon | Nej |
| Behörighet | `Service.authorize` med `clients.yaml`. Till exempel får polisen rapportera `S-OMHÄND` och `S-GJORD` men inte `S-REG` | Ja |
| Kommandohantering | `Service.execute`: ett kommando i taget, dubblettskydd, uppspelning, outbox | Ja |
| Motor | `Engine`, oförändrad | Ja |
| Konfiguration | `config/`, versionerad med kontrollsumma | Ja |
| Schemaläggare | Anropar `Service.tick(nu)` med jämna mellanrum | Nej (`tick` finns) |
| Utskick | `Service.dispatch(sender)`: lämnar outboxen till prenumeranterna | Ja, `sender` (till exempel webhook) saknas |
| Databas | `SqliteStore`: kommandologg, ärenden, outbox, prenumerationer, externa id | Ja (SQLite) |

### 10.2 Sekvensdiagram

Diagrammet följer exempel 12. Migrationsverket skapar fristerna. Polisen rapporterar omhändertagandet i efterhand. Tjänsten spelar upp ärendet, tillämpar kommandot och sparar allt i en transaktion. Schemaläggaren ger en varning som skickas till en prenumerant.

![Sekvensdiagram: polisens screening registreras i efterhand, och en varning skickas](diagrams/api-sekvens.svg)

Källa: [`api-sekvens.pu`](diagrams/api-sekvens.pu)

### 10.3 Kommandon

Ett ärende ändras bara genom kommandon. Samma funktion (`commands.apply`) används av tjänsten, vid uppspelning och av scenarierna, så motorn beter sig likadant med och utan databas.

| Kommando | Fält | Motorn |
|----------|------|--------|
| `create` | `template`, `start`, `start_code`, `wait`, `warning`, `references`, `data` | `create` |
| `adhoc` | `name`, `duration`, `start`, `rule`, `category`, `stop`, `target`, `backward`, `template_id` … | `create_adhoc` |
| `attribute` | `deadline`, `codes`, `requested`, `occurred` | `apply_attribute` |
| `event` | `code`, `data`, `occurred` | `record_event` |
| `advance` | — | `advance` |

Alla kommandon har `at` (tid för registrering) och kan ha `actor` och `source`. `occurred` är när det verkligen hände, om det var tidigare. Klockan flyttas till `at` före kommandot. Ett kommando med `at` före ärendets klocka flyttar inte klockan bakåt.

### 10.4 Tabeller

| Tabell | Innehåll |
|--------|----------|
| `commands` | `seq`, `case_id`, `client`, `idempotency_key`, `request_hash`, `command` (JSON), `result` (JSON), `config_version`, `recorded_at`. Unik på `(client, idempotency_key)`. Läggs bara till i |
| `cases` | `case_id`, `config_version` (när ärendet skapades), `replayed_with`, `clock`, `next_due`, `last_seq`, `state` (ögonblicksbild som JSON). Index på `next_due` |
| `outbox` | `kind` (`warning`, `outcome`, `retraction`), `key` (unik), `payload`, `sent_at`, `attempts`, `last_error` |
| `subscriptions` | `client`, `target`, `kinds`, `case_pattern`, `refs` |
| `external_ids` | `(client, external_id)` → `case_id` |
| `stat_events` | En rad per ändring: `case_ref` (pseudonym), `deadline_ref`, `event`, `occurred_at`, `registered_at`, `client`, `seq`, `template`, `template_version`, `kind`, `category`, `refs`, `data`, `config_version`. Läggs bara till i |
| `stat_daily` | `day`, `dims` (JSON: mall, version, typ, status, nivå, kategori, referenser), `count`, `computed_at` |
| `templates` | `template_id`, `version`, `status` (`draft`, `published`, `superseded`, `retired`), `definition` (JSON), `created_by`, `created_at`, `published_at`. Mallar som skapas i tjänsten |

`SqliteStore` använder bara standardbiblioteket. En PostgreSQL-lagring implementerar samma metoder, med `SELECT … FOR UPDATE` på ärendet i stället för `BEGIN IMMEDIATE`, och JSONB för tillståndet så att sökningar på referenser kan indexeras.

### 10.5 Gränssnitt

| Planerad HTTP-resurs | `Service` | Motorn |
|----------------------|-----------|--------|
| `GET /templates`, `GET /templates/{id}` | `cfg.templates` | — |
| `POST /calculate` | — | `compute_end` |
| `POST /cases/{case}/commands` med `Idempotency-Key` | `execute` | `commands.apply` |
| `GET /cases/{case}` | `get_case(case, client, language)` | `snapshot` |
| `GET /deadlines?status=&template=&ref.flow_start=` | `find` | — |
| `POST /subscriptions` | `subscribe` | — |
| `GET /catalog?lang=` | `catalog(client, language)` | — |
| `POST /templates`, `POST /templates/{id}/publish`, `POST /templates/{id}/retire` | `save_template`, `publish_template`, `retire_template` | — |
| `PUT /clients/{client}/external-ids/{id}` | `link_external` | — |
| `GET /statistics/deadlines`, `/current`, `/events`, `/kpis`, `/daily` | `stats_deadlines`, `stats_current`, `stats_events`, `stats_kpis`, `stats_daily` | — |
| (schemaläggare, en gång per dygn) | `daily_rollup(at)` | `advance` |
| (schemaläggare) | `tick(now)` | `advance` |
| (utskick) | `dispatch(sender)` | — |

Fel:

| Undantag | HTTP |
|----------|------|
| `NotAllowed` | 403. Klienten får inte använda mallen, händelsekoden, attributet eller ärendet |
| `InvalidRequest` | 400 eller 404. Okänd mall, ogiltig referens, ogiltig tid |
| `Conflict` | 409. Dubblettnyckeln användes för en annan begäran |
| Avvisad åtgärd | 409. Svaret har `rejected: true` och orsaken från motorn (`message` med kod och parametrar) |

### 10.6 Designbeslut för tjänsten

**Kommandologgen är sanningen.** Varje kommando sparas oföränderligt med klient, tid för registrering och tid då det inträffade. Inför varje kommando byggs ärendet om genom att loggen spelas upp med den aktuella konfigurationen. Det nya kommandot tillämpas på resultatet. Lyckas det sparas kommandot, ögonblicksbilden och nya meddelanden i outboxen i samma transaktion. Misslyckas det sparas ingenting. Uppspelningen sker i registreringsordning. Att spela upp i den ordning sakerna inträffade (API-09) skulle lösa ÖF-13.

**Ett ärende i taget.** `BEGIN IMMEDIATE` tar skrivlåset direkt, så två kommandon kan aldrig tillämpas samtidigt. I SQLite gäller låset hela databasen. I PostgreSQL låses bara ärendet, så olika ärenden kan behandlas parallellt.

**Tjänsten äger klockan.** Klienter anger när något inträffade. Tjänstens klocka (`clock`, kan styras i test) ger `at` när klienten inte anger det. `next_due` sparas per ärende efter varje kommando. `tick(nu)` kör ett `advance`-kommando för varje ärende vars `next_due` har passerats. Kommandot loggas, så uppspelningen ger samma varningar och följder.

**Dubblettskydd.** Samma klient och nyckel med samma begäran (SHA-256 över ärende och kommando) ger det sparade svaret med `replayed: true`. Samma nyckel med en annan begäran ger `Conflict`.

**Konfigurationsversion.** Ärendet sparar versionen det skapades med (`config_version`) och den det senast spelades upp med (`replayed_with`). Svaret har `config_changed: true` när de skiljer sig. Ärendet spelas upp med den aktuella konfigurationen. Att spara gamla versioner är en öppen fråga (ÖF-16).

**Outbox.** Efter varje kommando jämförs ögonblicksbildens varningar och följder med outboxen. Nya läggs till med en nyckel som `warning|A-1/F-AMMR-46#1|2027-08-26 00:00:00`. En återkallad följd ger ett meddelande av slaget `retraction`. `dispatch` lämnar meddelandena till de prenumerationer som matchar slag, ärende och referenser. Leveransen sker minst en gång: misslyckas ett utskick räknas `attempts` upp och meddelandet skickas igen nästa gång. Signering av webhooks hör till HTTP-lagret.

**Mallar från gränssnittet.** En klient med `manage_templates` sparar en mall som utkast (`save_template`). Utkastet kontrolleras med samma regler som konfigurationens mallar (`Config.check_template`). En publicerad version ändras aldrig: en ändring blir en ny version, och den tidigare blir `superseded`. När en frist skapas från en lagrad mall lägger tjänsten in versionen i kommandot (`template_version`). Motorn slår upp mallen som `id@version`, så en ny version ändrar inte frister som redan finns, och uppspelningen ger samma resultat. Vid uppspelning läses alla versioner som har publicerats, också avvecklade.

**Texter för id.** Varje referensvärde, kod och attribut i ögonblicksbilden har sin text (`labels`). Ett id som saknas i en öppen katalog får texten `null`, så att gränssnittet kan markera det. `catalog` ger allt ett gränssnitt behöver för att bygga formulär. Se [ui-krav.md](ui-krav.md).

**Referenser.** Mallar har referenser i konfigurationen, och klienten kan lägga till egna när fristen skapas (till exempel `flow_start: F-17`). `find` söker på dem i ögonblicksbilderna, och prenumerationer kan filtreras på dem.

**Ärenden mellan system.** `external_ids` kopplar ett systems eget id till tjänstens ärende-id.

**Dataminimering.** Tjänsten behöver inga personuppgifter, bara ärende-id, koder och tider. Data i händelsernas `data`-fält bör begränsas till det processerna behöver, till exempel förvarsgrund och om personen är sökande eller barn. Hur länge loggen sparas behöver beslutas (gallring).

**Tid och tidszon.** Tjänstelagret tar emot tider utan tidszon och tolkar dem som lokal tid i jurisdiktionen. HTTP-lagret ska ta emot tider med tidszon och lagra i UTC (API-04).

### 10.7 Statistik

Uppföljning och rapportering till EU sköts av en annan programvara (klienten `statistics-system`, rätten `statistics`). Den frågar tjänsten efter två saker: läget nu och historik.

| Fråga | `Service` | Källa | Svar |
|-------|-----------|-------|------|
| Direktdata | `stats_deadlines(client, at, filters)` | Ögonblicksbilderna | En rad per frist, med nivå vid `at` |
| Läget nu, räknat | `stats_current(client, group_by, at, filters)` | Ögonblicksbilderna | Antal per dimension |
| Historik | `stats_events(client, since, until, time, events, after_id, limit, as_of)` | `stat_events` | Händelser i id-ordning. `next_after_id` i svaret när det finns fler |
| Nyckeltal | `stats_kpis(client, since, until, group_by, as_of, filters)` | `stat_events` | Utfall, andel hållna, ledtid, förlängningar, bakdateringar per dimension |
| Dygnsräkning | `stats_daily(client, since, until, group_by)` | `stat_daily` | Antal per dag och dimension |

Dimensioner: `template`, `template_version`, `kind`, `status`, `level`, `category`, `flags`, `client`, `month`, `week` och `ref.<referenstyp>`, till exempel `ref.domain_end`.

**Hur händelserna skrivs.** När ett kommando har tillämpats jämför `statistics.derive` den nya ögonblicksbilden med den förra, i samma transaktion. Nya rader i motorns logg ger händelserna i den ordning de inträffade: `met`, `met_late`, `expired`, `overdue`, `consequence_pending`, `cancelled`, `stopped`, `warning`, `action_applied`, `action_rejected`, `retracted`, `restarted`, `reverted`, `counter_cap_reached`, `backdated_event` och `backdated_attribute`. Nya frister ger `created` och `started`. Statusar utan loggrad (`superseded`, `frozen`, `shadowed`, `procedure_changed`, och `met` efter en återkallad följd) tas från jämförelsen av statusarna. Eftersom loggen används blir också en frist som passeras och uppfylls inom samma kommando rätt: den får både `overdue` och `met_late`.

**Två tider.** `occurred_at` är när det hände i ärendet. `registered_at` är när tjänsten fick veta det. Historik och nyckeltal kan fråga på båda. Skillnaden mäter hur sent händelser registreras.

**Rättelser och `as_of`.** Ingen händelse ändras. En bakdaterad händelse som visar att en frist hölls ger `met` och `retracted`. Med `as_of` räknas bara det som var registrerat vid tidpunkten. En rapport kan därför återskapas exakt, och skillnaden mot i dag visar vad som rättats.

**Definitioner** (version `stats-1`). En frists slutresultat är dess sista händelse bland `met`, `met_late`, `expired`, `overdue`, `cancelled`, `stopped`, `superseded` och `procedure_changed`. En frist räknas i den period då slutresultatet inträffade. `decided` = `met` + `met_late` + `expired` + `overdue`. Andel hållna = `met` / `decided`. Ledtid = dagar från start till `met` eller `met_late`. Ersatta, avbrutna och stoppade frister räknas för sig och ingår inte i `decided`. När definitionerna ändras får de en ny version, och statistiken byggs om.

**Dygnsräkning.** Schemaläggaren anropar `daily_rollup` en gång per dygn. Den kör först `tick`, så att klockorna, nivåerna och utgångarna är aktuella. Sedan räknar den fristerna per kombination av mall, version, typ, status, nivå, kategori och referenser. Körs den igen samma dag ersätts dagens siffror. En dag som missas kan inte räknas i efterhand ur ögonblicksbilderna, men historiken i `stat_events` har allt som behövs för att räkna fram läget vid en tidpunkt.

**Dataskydd.** Ärende-id ersätts med `C-` och 16 tecken av HMAC-SHA256 med ett hemligt salt. Saltet läses från miljövariabeln i `statistics.salt_env` och står aldrig i konfigurationen. Saknas det används ett utvecklingssalt, och `python -m time_limits config` varnar. Grupper med färre fall än `statistics.min_count` döljs i sammanställningarna (`suppressed: true`). Historik och direktdata är radvisa och pseudonyma, och döljs inte.

**Ombyggnad.** `rebuild_statistics` skapar om alla händelser från kommandologgarna. Varje testkörning i tjänsteläget kontrollerar att ombyggnaden ger exakt samma händelser. Om den förra loggen inte är början av den nya (till exempel efter en ändring av konfigurationen) markeras att statistiken behöver byggas om, och svaren har `rebuild_needed: true`.

**Skala.** Frågorna läser tabellerna och räknar i Python. Det räcker för SQLite och måttliga mängder. I PostgreSQL bör nyckeltalen räknas i databasen med index på tid och mall, eller exporteras till statistiksystemets datalager (STA-12).

### 10.8 Integration med Eventströmmar (ny arkitektur)
Skiss: [`arkitektur.pu`](diagrams/arkitektur.pu). Kraven finns i [krav.md, avsnitt 9b](krav.md). Avsnitt 10.1 till 10.7 beskriver det tidigare upplägget med REST-anrop. Motorn, kommandologgen, outboxen och statistiken är desamma. Det som ändras är hur tjänsten tar emot och skickar.

**Komponenter.** Handläggningsstöd (Handläggare, Ärendesystem) skickar händelser till Eventströmmar. Tidsfrist-service prenumererar och läser och skriver databasen. Tidsfrist-applikationen innehåller tidsfristinstanserna, krisberedskap, upptäckta fel och översikten. Tidsfrist-service skickar vidare till andra handläggningsstöd (Mottagning, Förvar, Överklagande och Domstol, Statistik) och kan använda Camunda. SYG skriver direkt i databasen.

**Händelse, inte kommando.** Ett handläggningsstöd rapporterar vad som har hänt. Tidsfrist-service avgör vad motorn ska göra. Tolkningen är en tabell i konfigurationen: händelsetyp till kommando (`create`, `event`, `attribute`, `adhoc`). Då behöver inget handläggningsstöd känna till motorns kommandon, och tabellen kan ändras utan att avsändarna ändras. Den ursprungliga händelsen sparas ihop med kommandot i kommandologgen, så loggen fortsätter vara sanningen.

| Idag | Ny arkitektur |
|------|---------------|
| `client` i kommandot | Avsändande system i händelsen |
| `idempotency_key` | Händelse-id |
| `occurred` | Tid då det inträffade, i händelsen |
| `external_ids` | Referenser på fristen (`dossId`, `ärendeId` och avsändarens egen nyckel), med avsändande system |
| `subscriptions` med webhook | Utskick till handläggningsstöd, i ström eller direkt |
| `NotAllowed` (403) | Händelsen avvisas och sparas som fel |
| Avvisad åtgärd (409) | Händelsen sparas som fel med orsaken från motorn |

**Kafka Eventströmmar.** Kafka levererar minst en gång. Ordningen är garanterad bara inom en partition, så den nyckel som väljer partition avgör vilka händelser som behåller sin inbördes ordning, till exempel `ärendeId` eller `dossId`. Tidsfrist-service är en konsument. En händelse bekräftas (offset) först när databastransaktionen är klar. En omstart eller omleverans ger då en dubblett, och den tas av dubblettskyddet. Händelser som inte kan behandlas kan läggas i ett eget ämne för fel. Utskick går via outboxen till Kafka, så att databasen och meddelandet inte kommer ur takt. Kafka behåller händelser en begränsad tid, så kommandologgen är fortfarande sanningen.

**Dubblettskydd och ordning.** Strömmen levererar minst en gång. Därför gäller händelse-id som nyckel (INT-04). Ordningen är bara garanterad inom en partition, så händelser för samma ärende eller dossier behandlas ett i taget och bakdaterade händelser spelas upp i den ordning sakerna inträffade (INT-05). Den uppspelningen finns inte ännu. Idag spelas kommandon upp i registreringsordning.

**Dossier och ärende.** Ett `dossId` är en person (`individId`). Ett ärende kan omfatta flera `dossId`, till exempel en familj, och ett `dossId` kan ha flera ärenden igång samtidigt (INT-06). En frist har ett `case_id` i motorn. `ärendeId` sparas som referens på fristen, och `dossId` sparas som en referens som kan ha flera värden. `find` söker på båda: ett `dossId` ger personens frister i alla ärenden, ett `ärendeId` ger fristerna för alla personer i ärendet. Referenser med flera värden finns inte i Python-versionen, där varje referenstyp har ett värde. Sökningen på referenser behöver ett index per referenstyp i databasen.

**Frist-id och referenser.** Tjänsten skapar ett frist-id när fristen skapas. Id:t ändras aldrig. Ärendesystemet skickar sin egen nyckel för fristen i händelsen, och samma avsändare med samma nyckel ger alltid samma frist. Varje utgående meddelande (varning, följd, återkallad följd, utfall) innehåller frist-id och alla referenser som fristen har, oförändrade. Ärendesystemet kommer att ha frist-id på flera ställen: start och stopp i olika processer och delprocesser, och visning och larm i olika vyer. Därför måste id:t vara stabilt (INT-20) och en händelse kunna peka ut fristen med id eller med referenser (INT-18). Larm och uppdateringar skickas till varje vy som prenumererar via referenser, och har ett larm-id så att samma larm känns igen i flera vyer (INT-19). För att svaret ska gå att tolka måste kombinationen av referenser och mall peka ut en frist.

**Ägande.** Varje mall har en ägare i konfigurationen (INT-21). Ägaren får skapa, ändra och ta bort fristen. Andra system läser och tar emot meddelanden, och kan få rätt till enskilda åtgärder, till exempel en stopphändelse. En händelse från ett system som inte får göra åtgärden avvisas och sparas som fel. Ett enda ägarsystem per mall är normalfallet. Flera ägare behövs bara under övergången mellan gammalt och nytt ärendesystem.

**Spridning av ändringar.** När en handläggare gör något som stoppar, förlänger eller fryser en frist skickas ändringen till alla som har fristen (INT-22): ägaren och de system och vyer som prenumererar via referenser, till exempel Förvar och Mottagning. Meddelandet har frist-id, ny status, åtgärden och vem som utförde den. Ett larm upphör av sig självt när fristens läge ändras (INT-23). Kvittering läggs till om behovet visar sig.

**Fel.** En händelse som inte kan behandlas sparas med orsak och visas som upptäckt fel. Andra händelser fortsätter. Samma händelse-id med annat innehåll sparas som fel (INT-07).

**Utskick.** Outboxen är densamma. Utskicket skriver till strömmen eller direkt till det mottagande handläggningsstödet, enligt konfigurationen.

**Läsning.** Handläggare behöver se frister per ärende, per dossier och inne i en handläggningsprocess, och det kräver synkrona frågor. En smal läsdel behålls av 10.5: `GET /cases/{case}`, `GET /deadlines` med filter på `dossId`, `ärendeId` och process, samt översikten. Skrivande resurser utgår.

**SYG.** SYG skriver direkt i databasen. Skrivningen ska ge samma loggpost i kommandologgen och samma kontroll som en händelse (INT-10). Hur det löses är inte avgjort. Alternativen är en delad skrivfunktion i databasen eller att SYG går via Tidsfrist-service.

**Flera ärendesystem.** Gammalt och nytt ärendehanteringssystem använder samma tabeller och samma händelseformat (INT-12). Skillnaden ligger i avsändande system och i referenserna: varje system lägger in sina egna id och nycklar som referenser på fristen, och inget system behöver känna till det andra. Referenstyper kan vara gemensamma (`dossId`) eller systemspecifika, och de definieras i konfigurationen. När ett ärende flyttas till det nya systemet behålls fristen och dess id, och det nya systemets referenser läggs till (INT-17). Utskick går till avsändaren eller till de system konfigurationen anger. Kopplingen mellan systemens ärende-id är inte beslutad.

**Plattform.** Tjänsten byggs i Node. Python-versionen är referens och facit: YAML-konfigurationen och testfallen i [testfall.md](testfall.md) kan användas för att kontrollera Node-versionen.

**Öppna frågor.**
- Händelseformatet (INT-02).
- Partitionsnyckel. Ett ärende kan omfatta flera `dossId` och ett `dossId` kan ha flera ärenden, så ingen enskild nyckel ger ordning för båda. Preliminärt `ärendeId`, eftersom en frist hör till ett ärende. Det är troligen acceptabelt att händelser som gäller samma person i olika ärenden inte får någon inbördes ordning, men det är inte avgjort, hur länge Kafka behåller händelser och hur formatet versioneras.
- Gäller en frist en person eller hela ärendet? I ett familjeärende behöver vi veta om en frist skapas per `dossId` eller en gång för ärendet, och vad ett stopp för en person betyder för de andra.
- Hur SYG:s direktskrivning kontrolleras (INT-10).
- Id-koppling mellan gammalt och nytt ärendesystem (INT-12).
- Definition av krisberedskap och högt tryck (INT-13).
- Om Camunda ska användas, och till vad (INT-15).
