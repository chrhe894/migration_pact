# Tidsfristapplikationen (time_limits_app)
Krav, design, konfiguration, testfall och skärmbilder för tidsfristapplikationen. Tjänsten byggs om i Node. Den första Python-versionen finns kvar som referens i [`others/time_limits_python/`](../others/time_limits_python/README.md).
Tjänsten är till för Sverige och använder svenska texter. Programkod och konfigurationsnycklar är på engelska. Allt som kan skilja mellan rättsliga ramverk, processer och klientsystem är konfiguration, eftersom framtidens ärendehanteringssystem inte är kända.
| Mapp | Innehåll |
|------|----------|
| [`CURRENT.md`](CURRENT.md) | Läget just nu och var man fortsätter |
| [`docs/oversikt.md`](docs/oversikt.md) | Översikt för utvecklare och arkitekter |
| [`docs/krav.md`](docs/krav.md) | Krav med källor och öppna frågor. Avsnitt 9b gäller integration med Eventströmmar |
| [`docs/ui-krav.md`](docs/ui-krav.md) | Krav på ett gränssnitt, med skisser |
| [`docs/forvar-analys.md`](docs/forvar-analys.md) | Förvar: komplexiteten och hur applikationen hanterar den |
| [`docs/design.md`](docs/design.md) | Design. Avsnitt 10.8 gäller den nya arkitekturen |
| [`docs/testfall.md`](docs/testfall.md) | Testfall med spårbarhet mot kraven (genereras) |
| `docs/diagrams/` | Diagram (PlantUML och SVG), bland annat `arkitektur.pu` |
| `config/` | Konfiguration i YAML: kalender, regler, mallar, processer, referenstyper, kataloger, klienter och texter |
| `examples/` | Scenarier som visar och kontrollerar beteendet |
| `tests/` | Testfall i YAML och `coverage.yaml` |
| `ux/` | Skärmbilder av gränssnittet |
Python-koden läser `config/`, `tests/` och `examples/` härifrån. Kör den från [`others/time_limits_python/`](../others/time_limits_python/README.md).
