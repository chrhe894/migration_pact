# Testfall

Varje fil är ett testfall i samma format som exemplen i [`examples/`](../examples/README.md), med tre nycklar till: `id`, `covers` (kraven i [`docs/krav.md`](../docs/krav.md) som testfallet kontrollerar) och `mode`. Exemplen är också testfall (`EX-01` … `EX-13`).

Dokumentationen av testfallen, med spårbarhet mot kraven, genereras till [`docs/testfall.md`](../docs/testfall.md):

```bash
python -m time_limits test --quiet          # kör alla testfall och exempel i sina lägen
python tools/gen_testfall.py                # skriv docs/testfall.md
python tools/gen_testfall.py --check        # fel om dokumentet inte är aktuellt eller ett krav saknar täckning
```

Krav som kontrolleras i varje körning, och krav som inte kan testas automatiskt (med en manuell kontroll eller en planerad test), står i [`coverage.yaml`](coverage.yaml). Varje krav i `krav.md` måste finnas i ett testfall eller i `coverage.yaml`, annars ger `--check` fel.

## Format utöver exemplen

```yaml
id: TC-API-01                       # unikt. TC-område-nr för testfall, EX-nr för exempel
covers: [API-03, API-07]            # krav-id i docs/krav.md
mode: service                       # both (standard), direct eller service
steps:
  - time: 2027-03-01 09:00
    tick: true                      # schemaläggarens tick i stället för att flytta klockan (tjänst)
  - create: F-AMMR-46
    client: police                  # klientsystem i config/clients.yaml (tjänst). Standard: scenario
    key: pol-1                      # idempotensnyckel (tjänst)
    expect_error: {type: NotAllowed, contains: "template F-AMMR-46"}   # NotAllowed, Conflict, InvalidRequest
    expect_reply: {replayed: true, seq: 2}                              # fält i svaret (tjänst)
    expect_log: "text"              # en loggrad i ärendet innehåller texten (sträng eller lista)
    note: "fri text"                # visas i dokumentet
  - expect:                         # en kontroll eller en lista
      - {deadline: F-AMMR-46, end: 2027-09-01, explain: ["händelsedag"], target_end: 2027-03-08}
  - expect_outcome: {deadline: F-AMMR-39, status: CONSEQUENCE_PENDING, count: 1}
  - expect_find: {status: OVERDUE, template: "F-A*", references: {domain_end: RESPONSIBILITY}, count: 1}
  - expect_outbox: {count: 2, kinds: [warning, outcome]}               # tjänst
  - expect_case: {commands: 3, next_due: "2026-10-06 23:59", clock: "2026-10-05 08:00"}   # tjänst
  - define_template: {id: T-X, name: ..., duration: [10, days], start: [S-INL]}   # spara mall som utkast (tjänst)
    client: time-limits-ui
  - publish_template: T-X           # eller {id: T-X, version: 1} (tjänst)
  - retire_template: T-X            # (tjänst)
  - expect_catalog: {template: T-X, version: 1, status: published, action_labels: [Komplexitet],
                     reference_labels: {domain_start: Registrering, activity_start: null}}   # (tjänst)
  - expect_labels: {deadline: T-X, template_version: 1, description: "...",
                    references: {domain_start: Registrering}, codes: {S-INL: "..."}, attributes: {KOMPLEX: Komplexitet}}
  - run: [python, -m, time_limits, config]   # kommando i appens mapp. python = samma tolk
    expect_exit: 0
    expect_output: ["config 2026.12.1+"]
    expect_no_output: "Traceback"
```

- `explain` kontrollerar att beräkningens steg innehåller texten. Stegen är på scenariots språk.
- `expect_find` söker i alla ärenden: i motorn direkt, och i ögonblicksbilderna i tjänsten.
- `run`-steg körs en gång, i det första läget testfallet har.
- Nycklar som bara fungerar i tjänsten (`client`, `key`, `expect_reply`, `expect_outbox`, `expect_case`, `define_template`, `publish_template`, `retire_template`, `expect_catalog`) ger fel i ett testfall med `mode: direct`. Med `mode: both` körs de bara i tjänsteläget.
- `null` i `expect_labels` och `reference_labels` betyder ett id utan text (okänt id).

## Fixturer

`fixtures/broken/` är en konfiguration som ska avvisas (TC-CLI-01): följdkategorierna saknar de kategorier som mallarna använder.
