# Exempel

Varje fil är ett scenario. Kör alla med `python -m time_limits demo`, eller en fil med `python -m time_limits run examples/01_overforing_avvikande.yaml`. Raderna `expect…` kontrollerar resultatet. Kommandot avslutas med felkod 1 om någon kontroll inte stämmer.

Med `--service` körs varje steg som ett kommando till tjänsten, med SQLite i minnet. Kontrollerna görs då på ärendet som byggs om från kommandologgen. Till sist jämförs ärendet med samma kommandon körda direkt i motorn, och antalet meddelanden i outboxen kontrolleras.

```bash
python -m time_limits demo --quiet
python -m time_limits demo --quiet --service
```

| Fil | Vad scenariot visar |
|-----|---------------------|
| `01_overforing_avvikande.yaml` | Förlängning med ny startpunkt blir en ny frist (AMMR 46.2) |
| `02_underrattelse_for_sent.yaml` | Den nya fristen avbryts när startpunkten inte kommer i tid |
| `03_suspensiv_verkan.yaml` | Uppskjutande (43.3) och frysning (46.1) |
| `04_forvar_atergang.yaml` | Förkortning med återgång (45.3–45.4) |
| `05_provning_i_sak.yaml` | Gemensamt tak för förlängningsgrunder, uppskjutande med översyn (APR 35) |
| `06_screening_1182.yaml` | Minst två arbetsdagar (1182/71 art. 3.5) och förkortning |
| `07_tyst_godkannande.yaml` | Tyst godkännande som startar nya frister (AMMR 40.8) |
| `08_forvar_vuxen_sokande.yaml` | Förvarsprocessen: domstolsfrist och utebliven ny prövning (UtlL 10:19, 16:4) |
| `09_forvar_barn_sakerhet.yaml` | Sammanräkning över två perioder (UtlL 10:13 andra st.) |
| `10_adhoc_och_bakat.yaml` | Frister on demand, obestämd frist med mål, bakåträknad frist |
| `11_gransforfarande_kombination.yaml` | Förlängningar som inte får kombineras, förfarandebyte (APR 51.2, 53.2) |
| `12_polisens_screening_bakdaterad.yaml` | Bakdaterade händelser efter polisens screening, ansökan hos polisen (APR 27.3), återkallad följd |
| `13_bevakning_och_egenskaper.yaml` | Varning när en viss tid återstår, bevakningsnivå och egenskap |

Exemplen är också testfall (`EX-01` … `EX-13`). De och testfallen i [`tests/`](../tests/README.md) körs med `python -m time_limits test` och dokumenteras i [`docs/testfall.md`](../docs/testfall.md).

## Format

Nycklarna är engelska. Koder (mallar, händelser, attribut) är data från konfigurationen och skrivs som där. Förväntade värden anges med koder: status `RUNNING`, typ `SUCCESSOR`, nivå `WARNING`, egenskap `EXTENDED`, kategori `RESPONSIBILITY`. Utskriften visas på svenska (eller på språket i `language`).

```yaml
id: EX-14                            # testfallets id (se tests/README.md)
covers: [BER-03]                     # krav som exemplet kontrollerar
name: Kort namn
description: Längre text
case: A-1
language: sv                         # språk för utskriften (valfritt, standard från settings.yaml)
calendar:
  holidays: {2027-05-14: Klämdag}    # extra helgdagar i standardjurisdiktionen (valfritt)
warnings:                            # varningsgränser (valfritt, ersätter settings.yaml)
  default: [7, days]
  by_unit: {hours: [24, hours]}
save: utfall.json                    # spara tillståndet som JSON (valfritt)
steps:
  - time: 2027-03-01 09:00           # tid utan klockslag = 12:00
    create: F-AMMR-46                # frist från mall
    start_code: S-GODT               # valfritt
    wait: true                       # vänta på startpunkten i stället för att starta nu
    warning: [5, days]               # egen varningsgräns (valfritt)
    references: {flow_start: F-17}   # referenser (valfritt, se config/reference_types.yaml)
  - adhoc:                           # frist on demand
      name: ...
      duration: [2, days]            # null = obestämd
      target: [5, working_days]      # internt mål
      rule: EU_PACT
      category: NONE_STATED
      consequence: ...
      source: ...
      stop: [E-...]
      start_codes: [E-...]
      backward: true
      start: 2027-06-14 09:00
      template_id: ADHOC-X
      wait: true
  - attribute: AVVIK                 # ett eller en lista
    deadline: F-AMMR-46              # mall-id (kedjans huvud) eller frist-id
    requested: [6, months]           # valfritt
    expect_rejection: true           # valfritt
  - event: S-UNDERR
    data: {ground: FG-03}
    occurred: 2027-05-14 16:00       # bakdaterad: händelsen inträffade före time (gäller också create och attribute)
  - expect: {deadline: F-AMMR-46, kind: SUCCESSOR, end: 2030-05-15, status: RUNNING, duration: 3 years}
  - expect_outcome: {deadline: F-AMMR-46, category: RESPONSIBILITY, count: 1, date: 2030-05-15}
  - expect: {deadline: F-AMMR-46, level: WARNING, flags: EXTENDED}
  - expect_warning: {deadline: F-AMMR-46, count: 1, date: 2027-08-26}
  - expect_counter: {id: FV-BARNSÄK, cap_reached: 2027-06-22}
  - report: true
```

Mallarna och förvarsprocessen läses alltid från konfigurationen (`config/settings.yaml`). Ett scenario behöver inte ange dem.
