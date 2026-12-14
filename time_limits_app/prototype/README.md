# Demo: tidsfristtjänsten med anslutna system

En lokal webbdemo för krav- och designarbete. Den riktiga motorn, tjänsten och konfigurationen används. Individer, förlopp och tider är skapade för demon.

Gränssnittet är skrivet som ett system i drift: det finns inga texter om att data är skapade, och inga planerade händelser visas. Den här filen är till för den som kör demon.

```bash
cd time_limits_app
py -m prototype            # öppna http://127.0.0.1:8080/
py -m prototype --reset    # återställ till startläget
py -m prototype --port 8090
```

Prototypen använder bara Pythons standardbibliotek och PyYAML. Den lyssnar bara på den egna datorn (127.0.0.1). Databasen sparas i `prototype/prototype.db`, som git ignorerar.

## Vad man kan göra

| Sida | Innehåll | Krav i [ui-krav.md](../docs/ui-krav.md) |
|------|----------|----------------------------|
| Översikt | Antal per nivå, frister i varning eller passerade, frister som går ut snart, notiser till uppgiftslistan, vad systemen senast gjorde och ska göra | UI-01, UI-02 |
| Frister | Sök och filter på text, status, nivå, processlista, process och mall | UI-10–UI-12 |
| Individer | De 20 individerna, deras öppna frister och nästa planerade händelse | — |
| Individ | Tidslinje, frister med förklaring av beräkningen, referenser med texter, historik, räknare, följder. Lägga på åtgärdsattribut och registrera händelser, med förhandsvisning | UI-20–UI-29 |
| Ny frist | Skapa från mall (med provräkning) eller utan mall | UI-30–UI-32 |
| Mallar | Mallkatalogen med åtgärdsmenyer. Ny mall med koppling, längd och åtgärdsmeny, som utkast eller publicerad | UI-40–UI-44, UI-48 |
| Statistik | Dygnsräkning per nivå, nyckeltal per mall, läget nu per processlista | UI-60, UI-61 |
| Anslutna system | Systemen, deras behörigheter, vad de har skickat, statistiken och prenumerationerna | — |
| Om | Konfigurationsversion, regelverk, processer, system, JSON | — |

Överst flyttas **systemtiden** framåt: +1 timme, +1 dag, +1 vecka, +30 dagar eller till en vald tid. Systemen kör då de steg som infaller i perioden, dag för dag. Tjänsten räknar dygnsstatistik varje kväll och skickar notiser till uppgiftslistan.

Ärendena finns också som JSON, så som ett HTTP-API skulle ge dem: `/api/catalog`, `/api/frister`, `/api/individer/IND-0011`, `/api/mallar/F-AMMR-46` och `/api/statistik/kpis`.

## Anslutna system

| System | Klient | Gör |
|--------|--------|-----|
| Mottagning | `mottagning` | Ankomst vid gränsen, screening, Eurodac, ansökan vid gränsen |
| Ärendehantering | `arendehantering` | Registrering, prövning, ansvarsbedömning, överföring |
| Överklagande | `overklagande` | Överklaganden, suspensiv verkan och beslut i överklaganden |
| Förvar | `forvar` | Förvarsbeslut, ny prövning och frigivning |
| Statistik | `statistik` | Läser statistiken |
| Handläggare | `handlaggare` | Formulären i gränssnittet. Får också hantera mallar |

I ett senare skede kan systemen bytas mot andra myndigheters system, till exempel polisens och domstolarnas. Det kräver bara ändringar i `clients.yaml` och `journeys.py`.

Förloppen finns i [`journeys.py`](journeys.py): gränsen och registrering, prövning i sak, överföring till ansvarig stat (också avvikande, sent beslut och framställan som aldrig skickas), suspensiv verkan, förvar (vuxen och barn i säkerhetsärende) och gränsförfarande (sårbarhet och återvändande).

Två sätt att skapa frister visas:

- **Klientsystemet skapar fristen.** Ärendehantering skickar `create` när ansökan registreras. Så fungerar alla förlopp utom förvaret.
- **En process i tjänsten skapar fristerna.** Systemen skickar bara beslutshändelser (`BH-VERKST`, `BH-FRIGIVEN`), och förvarsprocessen i `config/processes/detention.yaml` startar och stoppar klockorna.

## Konfigurationen

`prototype/config/settings.yaml` använder den riktiga konfigurationen (jurisdiktion, EU-pakten, förvarsprocessen, kategorier och texter) och lägger till det som är lokalt för en driftsättning:

- `clients.yaml`: systemen och vad de får göra
- `catalogs.yaml`: aktiviteter och flöden, så att fristerna visar sin koppling till en processmodell

Så skulle en riktig driftsättning se ut: rättsligt innehåll delas, och systemkonfigurationen är lokal.

## Bilder

Skärmbilder finns i [`docs/prototype-bilder/`](../docs/prototype-bilder/). De togs efter en vecka i simulerad tid (22 mars 2027) och några ändringar från gränssnittet.

## Begränsningar

- Ingen inloggning och inga roller. Allt i gränssnittet görs som klienten `handlaggare`.
- Formulären skickar data till samma dator utan skydd mot förfalskade anrop (CSRF). Prototypen ska bara köras lokalt.
- Sidorna skapas på servern utan JavaScript. En riktig lösning skulle ha ett eget gränssnitt mot HTTP-API:et.
- Förhandsvisningen kör kommandot på en kopia av ärendet och sparar inget. Tjänsten saknar en sådan metod än, så prototypen gör det själv (`Demo.preview`).
