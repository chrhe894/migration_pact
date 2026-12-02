---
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
|---|--------|------------------------|----------------------|------------|-------------------|--------------|-----------------------------|------------|-------------------|-------------------|---------------|------------------|---------------|------------------|
| F-SCR-8-3 | | Screening | Screening | Screening vid yttre gräns (Screening art. 8.3) | 7 dagar | `S-OMHÄND` | Screeningen avslutas ändå och personen hänvisas vidare (18.5) | 1 | | | | | | |
| F-SCR-8-4 | | Screening | Screening | Screening inom territoriet (Screening art. 8.4) | 3 dagar | `S-OMHÄNDT` | Screeningen avslutas ändå och personen hänvisas vidare (18.5) | — | | | | | | |
| F-EUR-22 | | Screening | Eurodac | Biometri vid irreguljär gränspassage (Eurodac art. 22.2) | 72 timmar | `S-OMHÄND` | Skyldigheten kvarstår (22.5) | 2 | | | | | | |
| F-EUR-23 | | Screening | Eurodac | Biometri vid olaglig vistelse (Eurodac art. 23.2) | 72 timmar | `S-OLAGL` | Skyldigheten kvarstår (23.4) | 2 | | | | | | |
| F-EUR-24 | | Screening | Eurodac | Biometri efter sök och räddning (Eurodac art. 24.2) | 72 timmar | `S-LANDS` | Skyldigheten kvarstår (24.4) | 3 | | | | | | |
| F-APR-23 | | Registrering | Registrering | Företrädare för ensamkommande barn (asyl) (APR art. 23.2 b) | 15 arbetsdagar | `S-GJORD` | Ingen följd angiven | 2 | | | | | | |
| F-APR-27 | | Registrering | Registrering | Registrering av ansökan (APR art. 27.1) | 5 dagar | `S-GJORD` | Ingen följd angiven | 2 | | | | | | |
| F-APR-28 | | Registrering | Registrering | Inlämnande av ansökan (APR art. 28.1) | 21 dagar | `S-REG` | Implicit återkallelse om sökanden utan godtagbara skäl inte lämnat in (41.1 a). Myndigheten får skjuta upp beslutet (41.4) | 2 | | | | | | |
| F-RCD-27 | | Registrering | Registrering | Företrädare för ensamkommande barn (mottagande) (Mottagandedirektivet art. 27.1 b) | 15 arbetsdagar | `S-GJORD` | Ingen följd angiven | 2 | | | | | | |
| F-EUR-15 | | Registrering | Eurodac | Biometri för sökande till Eurodac (Eurodac art. 15.1) | 72 timmar | `S-REG` eller `S-BIOTAG` | Skyldigheten kvarstår (15.1 andra st.) | 2 | | | | | | |
| F-AMMR-39 | | Registrering | Ansvar | Framställan om övertagande (AMMR art. 39.1) | 2 månader | `S-REG` | Registreringsstaten blir ansvarig (39.1 tredje st.) | 8 | | | | | | |
| F-APR-29-9 | | Registrering | Asylförfarande | Sökandehandlingens giltighet (APR art. 29.9) | 12 månader | `S-UTFÄRD` | Handlingen slutar gälla. Giltigheten ger inte i sig rätt att stanna kvar | 1 | | | | | | |
| F-APR-35-1 | | Registrering | Asylförfarande | Upptagandeprövning (APR art. 35.1) | 2 månader | `S-INL` | Uttryckligen ingen följd. Ansökan blir inte prövningsbar (35.1 tredje st.) | 4 | | | | | | |
| F-APR-35-4 | | Registrering | Asylförfarande | Prövning i sak (APR art. 35.4) | 6 månader | `S-INL` eller `S-INLANSV` | Ingen följd angiven | 5 | | | | | | |
| F-APR-35-3 | | Registrering | Asylförfarande | Påskyndat prövningsförfarande (APR art. 35.3) | 3 månader | `S-INL` | Ingen följd angiven | 2 | | | | | | |
| F-APR-51-2 | | Registrering | Gränsförfarande | Gränsförfarandet för asyl (APR art. 51.2) | 12 veckor | `S-REG` | Sökanden tillåts resa in, utom när 2024/1349 art. 4 tar vid | 3 | | | | | | |
| F-EUR-20 | | Eurodac | Eurodac | Biometri vid nationell vidarebosättning (Eurodac art. 20.1) | 72 timmar | `S-BEVILJ` | Skyldigheten kvarstår (20.2) | 1 | | | | | | |
| F-EUR-26 | | Eurodac | Eurodac | Biometri vid tillfälligt skydd (Eurodac art. 26.2) | 10 dagar | `S-TSKYDD` | Skyldigheten kvarstår (26.3). Tillämpas från 12 juni 2029 (63.2) | 2 | | | | | | |
| F-EUR-29-9 | | Eurodac | Eurodac | Lagring vid tillfälligt skydd (Eurodac art. 29.9) | 1 år | `S-TSKYDD` | Uppgifterna raderas automatiskt (29.10) | 1 | | | | | | |
| F-AMMR-41A | | Eurodac | Ansvar | Avisering om återtagande (AMMR art. 41.1) | 2 veckor | `S-TRÄFF` | Den ansvariga statens skyldighet att återta påverkas inte (41.1) | 5 | | | | | | |
| F-AMMR-23 | | Ansvar | Ansvar | Företrädare för ensamkommande barn (ansvar) (AMMR art. 23.2 b) | 15 arbetsdagar | `S-INL` | Ingen följd angiven | 2 | | | | | | |
| F-AMMR-40 | | Ansvar | Ansvar | Svar på framställan om övertagande (AMMR art. 40.1) | 1 månad | `S-MOTTFR` | Tyst godkännande, framställan anses godtagen (40.8) | 7 | | | | | | |
| F-AMMR-41B | | Ansvar | Ansvar | Bekräftelse av avisering om återtagande (AMMR art. 41.3) | 2 veckor | `S-MOTTAV` | Tyst bekräftelse (41.4) | 3 | | | | | | |
| F-AMMR-42 | | Ansvar | Ansvar | Beslut om överföring (AMMR art. 42.1) | 2 veckor | `S-GODT` eller `S-BEKR` | Ingen följd angiven. Hålls personen i förvar ska den friges (45.4) | — | | | | | | |
| F-AMMR-46 | | Ansvar | Ansvar | Överföring (AMMR art. 46.1) | 6 månader | `S-GODT` eller `S-BEKR` | Den ansvariga staten befrias och ansvaret övergår till den överförande staten (46.2) | 13 | | | | | | |
| F-AMMR-IR10 | | Ansvar | Ansvar | Svar på begäran om information (beroende person, familj till ensamkommande barn) (2025/2055 art. 10.2, 11.4) | 2 veckor | `S-INFOBEG` | Ingen följd angiven. Texten säger "ska sträva efter" | 1 | | | | | | |
| F-AMMR-67-9 | | Solidaritet | Solidaritet | Besked från omfördelningsstaten (AMMR art. 67.9) | 1 vecka | `S-OMFINFO` | Tyst bekräftelse, skyldighet att omfördela (67.9 sista st.) | 2 | | | | | | |
| F-AMMR-67-10 | | Solidaritet | Solidaritet | Beslut om överföring vid omfördelning (AMMR art. 67.10) | 1 vecka | `S-OMFBEKR` | Ingen följd angiven | — | | | | | | |
| F-AMMR-67-11 | | Solidaritet | Solidaritet | Överföring vid omfördelning (AMMR art. 67.11) | 4 veckor | `S-OMFBEKR` | Ingen följd angiven. 67.13 hänvisar inte till 46.2 | 1 | | | | | | |
| F-APR-67-7 | | Asylförfarande | Asylförfarande | Överklagandefrist (APR art. 67.7 b, UtlL 14:1 a) | 3 veckor | `S-DELGIV` | Ingen följd angiven | 1 | | | | | | |
| F-AMMR-37 | | Gränsförfarande | Ansvar | Ansvarets upphörande efter gränsförfarandet (AMMR art. 37.2) | 15 månader | `S-SLUTGR` | Skyldigheterna enligt 36.1 upphör. En senare ansökan är en ny ansökan | 1 | | | | | | |
| F-RET-4-2 | | Gränsförfarande | Återvändande vid gräns | Gränsförfarandet för återvändande (2024/1349 art. 4.2) | 12 veckor | `S-EJSTANNA` | Återvändandet fortsätter enligt direktiv 2008/115/EG (4.4) | 1 | | | | | | |

## Åtgärdsmeny

| Frist * | Åtgärdsattribut * | Typ * | Ny frist * | Ny startpunkt * | Utlöses * | Omfattning * | Krav * | Källa * | Tidigare rad * |
|---------|-------------------|-------|------------|-----------------|---------|--------------|--------|---------|----------------|
| F-SCR-8-3 | `GRÄNS72` | Förkortning | 4 dagar |  | Gäller direkt | Ärendet |  | Screening 8.3 andra st. | FK1 |
| F-EUR-22 | `TEKNIK` | Förlängning | +högst 48 timmar (totalt högst 120 timmar) |  | Myndigheten beslutar | System eller medlemsstat (nationell kontinuitetsplan) |  | Eurodac 22.6 andra st. | 3 |
| F-EUR-22 | `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | Ärendet |  | Eurodac 22.6 | 6 |
| F-EUR-23 | `TEKNIK` | Förlängning | +högst 48 timmar (totalt högst 120 timmar) |  | Myndigheten beslutar | System eller medlemsstat (nationell kontinuitetsplan) |  | Eurodac 23.5 andra st. | 5 |
| F-EUR-23 | `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | Ärendet |  | Eurodac 23.5 | 6 |
| F-EUR-24 | `TEKNIK` | Förlängning | +högst 48 timmar (totalt högst 120 timmar) |  | Myndigheten beslutar | System eller medlemsstat (nationell kontinuitetsplan) |  | Eurodac 24.5 andra st. | 1 |
| F-EUR-24 | `PLÖTSL` | Förlängning | +högst 48 timmar (totalt högst 120 timmar) |  | Myndigheten beslutar | Medlemsstaten, under den period som anmälts | Anmälan till kommissionen och övriga medlemsstater. Gäller under den period som anges i anmälan, högst en månad | Eurodac 24.6 | 2 |
| F-EUR-24 | `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | Ärendet |  | Eurodac 24.5 | 6 |
| F-APR-23 | `MASSINFL` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) |  | Myndigheten beslutar | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå |  | APR 23.3 | 8 |
| F-APR-23 | `EXCEPT` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) |  | Myndigheten beslutar | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå |  | APR 23.3 | 8 |
| F-APR-27 | `MASSINFL` | Förlängning | 15 dagar |  | Gäller direkt | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå |  | APR 27.5 | 7 |
| F-APR-27 | `KRIS` | Förlängning | 4 veckor |  | Rådsbeslut | Medlemsstaten. Rådets beslut riktas till staten och texten begränsar inte undantagen geografiskt | Vid kris enligt art. 1.4 a bara under perioden i det ursprungliga rådsbeslutet (Kris 10.4). Personer med särskilda mottagandebehov och barn med familj registreras först (10.2) | Kris 10.1 | K1 |
| F-APR-28 | `MASSINFL` | Förlängning | högst 2 månader |  | Gäller direkt | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå | Sökanden får en bokad tid senast två månader från registreringen | APR 28.5 | 12 |
| F-APR-28 | `GRÄNS` | Förkortning | 5 dagar |  | Gäller direkt | Ärendet |  | APR 51.1 | FK2 |
| F-RCD-27 | `MASSINFL` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) |  | Myndigheten beslutar | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå | Åtgärderna i beredskapsplanen (art. 32) räcker inte. Kommissionen och asylbyrån underrättas. Upp till 50 barn per företrädare | Mottagandedirektivet 27.1 | 8, 13 |
| F-RCD-27 | `EXCEPT` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) |  | Myndigheten beslutar | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå | Kommissionen och asylbyrån underrättas | Mottagandedirektivet 27.1 | 8, 13 |
| F-EUR-15 | `TEKNIK` | Förlängning | +högst 48 timmar (totalt högst 120 timmar) |  | Myndigheten beslutar | System eller medlemsstat (nationell kontinuitetsplan) |  | Eurodac 15.2 andra st. | 4, 10 |
| F-EUR-15 | `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | Ärendet |  | Eurodac 15.2 | 11 |
| F-AMMR-39 | `TRÄFF` | Förkortning | 1 månad | `S-TRÄFF` | Gäller direkt | Ärendet |  | AMMR 39.1 andra st. | FK3 |
| F-AMMR-39 | `FÖRVAR` | Förkortning | 2 veckor | `S-REG` | Gäller direkt | Ärendet |  | AMMR 45.1 första st. | FK5 |
| F-AMMR-39 | `FÖRVAR` + `FÖRVSEN` | Förkortning | 1 vecka | `S-FÖRVAR` | Gäller direkt | Ärendet |  | AMMR 45.1 andra st. | FK6 |
| F-AMMR-39 | `UNDANH` | Förlängning | till `H-SVARFÖRS` |  | Gäller direkt | Ärendet | Förlängningen är lika lång som svaret på begäran om information försenats (51.5) | AMMR 51.5 | 14 |
| F-AMMR-39 | `KRIS` | Förlängning | 4 månader | `S-REG` | Rådsbeslut | Medlemsstaten. Rådets beslut riktas till staten och texten begränsar inte undantagen geografiskt |  | Kris 12.2 a | K2 |
| F-AMMR-39 | `UAM` | Följd uteblir | till `H-FÖRSTBESL` |  | Myndigheten beslutar | Ärendet | Staten bedömer att det är för barnets bästa. Särskilt vid art. 26, 27 och 34 | AMMR 39.1 fjärde st. |  |
| F-AMMR-39 | `BILAT` | Förkortning | enligt avtal |  | Avtal | Två medlemsstater |  | AMMR 53.1 b | FK9 |
| F-AMMR-39 | `DRIFT` | Ingen påverkan | — |  | Gäller direkt | Nationell åtkomstpunkt | Fristen får inte skjutas upp under avbrottet. Översändandeloggen visar tidpunkten | 2025/2055 art. 6.3 |  |
| F-APR-29-9 | `ANSVSTAT` | Förlängning | till `H-EJSTANNA` |  | Gäller direkt | Ärendet |  | APR 29.9 | 9 |
| F-APR-35-1 | `MASSINFL` | Förlängning | +högst 2 månader (totalt högst 4 månader) |  | Myndigheten beslutar | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå |  | APR 35.2 | 19 |
| F-APR-35-1 | `KOMPLEX` | Förlängning | +högst 2 månader (totalt högst 4 månader) |  | Myndigheten beslutar | Ärendet |  | APR 35.2 | 19 |
| F-APR-35-1 | `SÖKFÖRS` | Förlängning | +högst 2 månader (totalt högst 4 månader) |  | Myndigheten beslutar | Ärendet |  | APR 35.2 | 19 |
| F-APR-35-1 | `SENANS` | Förkortning | 10 arbetsdagar |  | Gäller direkt | Ärendet |  | APR 35.1 andra st., 38.1 e | FK10 |
| F-APR-35-4 | `MASSINFL` | Förlängning | +högst 6 månader (totalt högst 12 månader) |  | Myndigheten beslutar | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå |  | APR 35.5 | 20 |
| F-APR-35-4 | `KOMPLEX` | Förlängning | +högst 6 månader (totalt högst 12 månader) |  | Myndigheten beslutar | Ärendet |  | APR 35.5 | 20 |
| F-APR-35-4 | `SÖKFÖRS` | Förlängning | +högst 6 månader (totalt högst 12 månader) |  | Myndigheten beslutar | Ärendet |  | APR 35.5 | 20 |
| F-APR-35-4 | `PÅSKYND` | Förkortning | 3 månader |  | Gäller direkt | Ärendet |  | APR 35.3, 42 | FK11 |
| F-APR-35-4 | `OSÄKURSPR` | Uppskjutande | högst 21 månader |  | Myndigheten beslutar | Ärendet | Översyn av ursprungslandet minst var fjärde månad. Sökanden informeras om skälen. Kommissionen och asylbyrån informeras | APR 35.7 |  |
| F-APR-35-3 | `KOMPLEX` | Förfarandebyte | 6 månader |  | Myndigheten beslutar | Ärendet | Prövningen fortsätter enligt 35.4. Sökanden underrättas | APR 42.2 |  |
| F-APR-35-3 | `SÅRBAR` | Förfarandebyte | 6 månader |  | Myndigheten beslutar | Ärendet |  | APR 21.2 |  |
| F-APR-51-2 | `OMFÖRD` | Förlängning | 16 veckor |  | Gäller direkt | Ärendet | Inte med `KRIS` | APR 51.2 tredje st. | 21 |
| F-APR-51-2 | `KRIS` | Förlängning | +högst 6 veckor (totalt högst 18 veckor) |  | Rådsbeslut | Medlemsstaten. Rådets beslut riktas till staten och texten begränsar inte undantagen geografiskt | Inte med `OMFÖRD` | Kris 11.1 | K8 |
| F-APR-51-2 | `SÅRBAR` | Förfarandebyte | 6 månader |  | Myndigheten beslutar | Ärendet | Sökanden tillåts resa in och prövas i ordinarie förfarande. Gäller också grunderna i 53.2 a och e | APR 53.2, Kris 11.7, 11.9 |  |
| F-EUR-20 | `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | Ärendet |  | Eurodac 20.3 | 23 |
| F-EUR-26 | `TEKNIK` | Förlängning | +högst 48 timmar |  | Myndigheten beslutar | System eller medlemsstat (nationell kontinuitetsplan) |  | Eurodac 26.4 andra st. | 22 |
| F-EUR-26 | `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | Ärendet |  | Eurodac 26.4 | 23 |
| F-EUR-29-9 | `TSKYDD` | Förlängning | till `H-SKYDDSLUT` |  | Gäller direkt | Ärendet | Förlängs med ett år i taget | Eurodac 29.9 | 24 |
| F-AMMR-41A | `FÖRVAR` | Förkortning | 2 veckor | `S-REG` | Gäller direkt | Ärendet |  | AMMR 45.1 första st. | FK5 |
| F-AMMR-41A | `FÖRVAR` + `FÖRVSEN` | Förkortning | 1 vecka | `S-FÖRVAR` | Gäller direkt | Ärendet |  | AMMR 45.1 andra st. | FK6 |
| F-AMMR-41A | `KRIS` | Förlängning | 1 månad |  | Rådsbeslut | Medlemsstaten. Rådets beslut riktas till staten och texten begränsar inte undantagen geografiskt |  | Kris 12.2 c | K4 |
| F-AMMR-41A | `BILAT` | Förkortning | enligt avtal |  | Avtal | Två medlemsstater |  | AMMR 53.1 b | FK9 |
| F-AMMR-41A | `DRIFT` | Ingen påverkan | — |  | Gäller direkt | Nationell åtkomstpunkt |  | 2025/2055 art. 6.3 |  |
| F-AMMR-23 | `MASSINFL` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) |  | Myndigheten beslutar | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå |  | AMMR 23.2 tredje st. | 13 |
| F-AMMR-23 | `EXCEPT` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) |  | Myndigheten beslutar | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå |  | AMMR 23.2 tredje st. | 13 |
| F-AMMR-40 | `TRÄFF` | Förkortning | 2 veckor |  | Gäller direkt | Ärendet |  | AMMR 40.2 | FK4 |
| F-AMMR-40 | `BRÅDSK` | Förkortning | 1 vecka |  | Annan stat | Ärendet | Anmodande stat anger svarsfristen, minst en vecka. Går det inte ska svar ges inom två veckor (40.7) | AMMR 39.2, 40.7 |  |
| F-AMMR-40 | `FÖRVAR` | Förkortning | 1 vecka |  | Gäller direkt | Ärendet |  | AMMR 45.2 | FK7 |
| F-AMMR-40 | `KRIS` | Förlängning | 2 månader |  | Rådsbeslut | Medlemsstaten. Rådets beslut riktas till staten och texten begränsar inte undantagen geografiskt |  | Kris 12.2 b | K3 |
| F-AMMR-40 | `OMPRÖV` | Ingen påverkan | — |  | Gäller direkt | Ärendet | En begäran om omprövning förlänger inte fristerna i 40.1 och 40.7 | 2025/2055 art. 9.2 |  |
| F-AMMR-40 | `BILAT` | Förkortning | enligt avtal |  | Avtal | Två medlemsstater |  | AMMR 53.1 b | FK9 |
| F-AMMR-40 | `DRIFT` | Ingen påverkan | — |  | Gäller direkt | Nationell åtkomstpunkt |  | 2025/2055 art. 6.3 |  |
| F-AMMR-41B | `KRIS` | Förlängning | 1 månad |  | Rådsbeslut | Medlemsstaten. Rådets beslut riktas till staten och texten begränsar inte undantagen geografiskt |  | Kris 12.2 c | K5 |
| F-AMMR-41B | `BILAT` | Förkortning | enligt avtal |  | Avtal | Två medlemsstater |  | AMMR 53.1 b | FK9 |
| F-AMMR-41B | `DRIFT` | Ingen påverkan | — |  | Gäller direkt | Nationell åtkomstpunkt |  | 2025/2055 art. 6.3 |  |
| F-AMMR-46 | `FRIHETSB` | Förlängning | högst 1 år |  | Myndigheten beslutar | Ärendet |  | AMMR 46.2 | 15a–15d |
| F-AMMR-46 | `AVVIK` | Förlängning | högst 3 år | `S-UNDERR` | Myndigheten beslutar | Ärendet | Underrättelse till den ansvariga staten utan dröjsmål och inom sexmånadersperioden (2025/2055 art. 28.2–28.3) | AMMR 46.2 | 16a–16d |
| F-AMMR-46 | `MOTST` | Förlängning | högst 3 år | `S-UNDERR` | Myndigheten beslutar | Ärendet | Som AVVIK | AMMR 46.2 | 16a–16d |
| F-AMMR-46 | `AVSIKT` | Förlängning | högst 3 år | `S-UNDERR` | Myndigheten beslutar | Ärendet | Som AVVIK | AMMR 46.2 | 16a–16d |
| F-AMMR-46 | `MEDICIN` | Förlängning | högst 3 år | `S-UNDERR` | Myndigheten beslutar | Ärendet | Som AVVIK | AMMR 46.2 | 16a–16d |
| F-AMMR-46 | `TILLGÄNG` | Förlängning | 3 månader | `S-TILLG` | Gäller direkt | Ärendet |  | AMMR 46.2 andra st. |  |
| F-AMMR-46 | `SUSP` | Frysning | 6 månader på nytt | `S-SLUTBESL` | Domstol | Ärendet |  | AMMR 46.1 | 17a–17d |
| F-AMMR-46 | `SUSPBEG` | Uppskjutande | till `H-DOMSUSP` |  | Domstol | Ärendet | Överföring får inte verkställas förrän domstolen beslutat, inom en månad. Fristen löper under tiden. Avslås begäran blir det ingen ny startpunkt | AMMR 43.3 |  |
| F-AMMR-46 | `FÖRVAR` | Förkortning | 5 veckor |  | Gäller direkt | Ärendet |  | AMMR 45.3 a | FK8 |
| F-AMMR-46 | `FÖRVAR` + `SUSP` | Frysning | 5 veckor på nytt | `S-SUSPSLUT` | Domstol | Ärendet |  | AMMR 45.3 b | 18a–18d |
| F-AMMR-46 | `KRIS` | Förlängning | 1 år |  | Rådsbeslut | Medlemsstaten. Rådets beslut riktas till staten och texten begränsar inte undantagen geografiskt |  | Kris 12.2 d | K6 |
| F-AMMR-46 | `KRIS` + `SUSP` | Frysning | 1 år på nytt | `S-SLUTBESL` | Domstol | Medlemsstaten. Rådets beslut riktas till staten och texten begränsar inte undantagen geografiskt; Ärendet |  | Kris 12.2 d | K7 |
| F-AMMR-46 | `KRISANSV` | Uppskjutande | till `H-KRISSLUT`, högst 1 år |  | Rådsbeslut | Den ansvariga medlemsstaten | Överföring verkställs inte förrän den ansvariga staten inte längre är i kris, om den inte samtycker | Kris 12.4 |  |
| F-AMMR-IR10 | `MERUTRED` | Förlängning | +2 veckor (totalt 4 veckor) |  | Myndigheten beslutar | Ärendet | Den anmodade staten informerar om att ytterligare två veckor behövs. Fristerna i AMMR 39.1 och 40.1 förlängs inte (11.5) | 2025/2055 art. 10.2, 11.4 |  |
| F-AMMR-67-9 | `KOMPLEX` | Förlängning | högst 2 veckor |  | Myndigheten beslutar | Ärendet | Meddela den gynnade staten inom den första veckan (2025/2055 art. 19) | AMMR 67.9 tredje st. | S1 |
| F-AMMR-67-9 | `MÅNGAÄR` | Förlängning | högst 2 veckor |  | Myndigheten beslutar | Omfördelningsstaten | Meddela via DubliNet med exakt period, även till EU-solidaritetssamordnaren och asylbyrån (2025/2055 art. 19.2) | AMMR 67.9 tredje st. | S1 |
| F-AMMR-67-11 | `SUSP` | Frysning | 4 veckor på nytt | `S-SLUTBESL` | Domstol | Ärendet |  | AMMR 67.11 | S2 |
| F-APR-67-7 | `NEKAPÅSK` | Förkortning | 1 vecka |  | Gäller direkt | Ärendet | Svensk längd (UtlL 14:1 a). APR: minst 5, högst 10 dagar | APR 67.7 a, UtlL 14:1 a | FK13 |
| F-AMMR-37 | `ÅTERTPÅG` | Förlängning | till `H-ÅTERTKLAR` |  | Gäller direkt | Ärendet |  | AMMR 37.3 |  |
| F-RET-4-2 | `KRIS` | Förlängning | +högst 6 veckor (totalt högst 18 veckor) |  | Rådsbeslut | Medlemsstaten. Rådets beslut riktas till staten och texten begränsar inte undantagen geografiskt | Gäller vid kris, inte vid force majeure | 2024/1349 art. 6.1 | K9 |

## Åtgärdsattribut

| Kod * | Namn * | Slag * | Omfattning * | Beskrivning * |
|-------|--------|--------|--------------|---------------|
| `FRIHETSB` | Frihetsberövad | Ärende | Ärendet | Överföringen har inte kunnat verkställas därför att personen varit frihetsberövad |
| `AVVIK` | Avvikit | Ärende | Ärendet | Personen eller en familjemedlem som ska överföras tillsammans med personen har avvikit |
| `MOTST` | Fysiskt motstånd | Ärende | Ärendet | Personen eller familjemedlemmen motsätter sig fysiskt överföringen |
| `AVSIKT` | Avsiktligt olämplig | Ärende | Ärendet | Personen eller familjemedlemmen ser avsiktligt till att tillståndet inte medger överföringen |
| `MEDICIN` | Medicinska krav | Ärende | Ärendet | Personen eller familjemedlemmen uppfyller inte de medicinska kraven för överföringen |
| `TILLGÄNG` | Åter tillgänglig | Ärende | Ärendet | Personen blir tillgänglig igen och mindre än tre månader återstår av sexmånadersfristen |
| `SUSP` | Suspensiv verkan | Ärende | Ärendet | Domstolen har beviljat suspensiv verkan vid överklagande eller omprövning av överföringsbeslutet (AMMR 43.3) |
| `SUSPBEG` | Begärd suspensiv verkan | Ärende | Ärendet | Personen har begärt suspensiv verkan och domstolen har ännu inte beslutat |
| `FÖRVAR` | Förvar | Ärende | Ärendet | Personen hålls i förvar enligt AMMR art. 44 |
| `FÖRVSEN` | Senare förvar | Ärende | Ärendet | Förvaret började senare än vid registreringen. Används tillsammans med FÖRVAR |
| `TRÄFF` | Träff i Eurodac eller VIS | Ärende | Ärendet | Träff på uppgifter enligt Eurodac art. 22 eller 24 |
| `BRÅDSK` | Brådskande svar | Ärende | Ärendet | Anmodande stat har begärt brådskande svar eftersom ansökan registrerats efter beslut om nekad inresa eller återvändande (AMMR 39.2) |
| `UNDANH` | Undanhållna uppgifter | Ärende | Ärendet | Den anmodade staten har vid informationsutbyte undanhållit uppgifter som visar att den är ansvarig |
| `UAM` | Ensamkommande barn | Ärende | Ärendet | Sökanden är ett ensamkommande barn och det bedöms vara för barnets bästa |
| `ÅTERTPÅG` | Återtagande pågår | Ärende | Ärendet | Personen har ansökt i en annan medlemsstat inom perioden och ett återtagande pågår när perioden löper ut |
| `MERUTRED` | Mer utredning | Ärende | Ärendet | Övertygande bevisning visar att ytterligare undersökningar ger mer exakt information |
| `OMPRÖV` | Begäran om omprövning | Ärende | Ärendet | Anmodande stat begär omprövning efter avslag eller icke-bekräftelse |
| `HÄLSA` | Hälsohinder | Ärende | Ärendet | Biometrin kan inte tas på grund av åtgärder för att skydda personens hälsa eller folkhälsan |
| `GRÄNS72` | Mer än 72 timmar vid gränsen | Ärende | Ärendet | Person enligt Screening art. 5.1 a, som omfattas av Eurodac art. 23.1 och 23.4, har fysiskt uppehållit sig vid den yttre gränsen i mer än 72 timmar |
| `GRÄNS` | Gränsförfarande | Ärende | Ärendet | Ansökan prövas i gränsförfarandet för asyl |
| `PÅSKYND` | Påskyndat förfarande | Ärende | Ärendet | En grund i APR art. 42.1 eller 42.3 är tillämplig |
| `SENANS` | Sen ansökan efter återvändandebeslut | Ärende | Ärendet | Ansökan gjordes först efter sju arbetsdagar från att beslutet om återvändande mottogs, sökanden var informerad om följderna och inga nya relevanta faktorer har framkommit (APR 38.1 e) |
| `NEKAPÅSK` | Beslut med kortare överklagandefrist | Ärende | Ärendet | Beslut att neka prövning, eller avslag som implicit återkallad, ogrundad eller uppenbart ogrundad när en grund i APR 42.1 eller 42.3 gällde |
| `SÅRBAR` | Särskilda behov | Ärende | Ärendet | Nödvändigt stöd kan inte ges till sökande med särskilda mottagandebehov eller behov av särskilda förfarandegarantier, eller det finns medicinska skäl |
| `OMFÖRD` | Omfördelad | Ärende | Ärendet | Personen har omfördelats enligt AMMR 67.11 till en stat som tillämpar gränsförfarandet |
| `ANSVSTAT` | Utfärdad av ansvarig stat | Ärende | Ärendet | Sökandehandlingen utfärdas av den ansvariga medlemsstaten |
| `OSÄKURSPR` | Osäkert ursprungsland | Ärende | Ärendet | Osäkra förhållanden i ursprungslandet som väntas vara tillfälliga gör att beslut inte rimligen kan fattas i tid |
| `TSKYDD` | Tillfälligt skydd består | Ärende | Ärendet | Det tillfälliga skyddet varar fortfarande |
| `MASSINFL` | Oproportionellt många ansökningar | Läge | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå | Oproportionellt stort antal ansökningar inom samma tid, så att fristen inte kan hållas. Inte kris, inget EU-beslut |
| `EXCEPT` | Andra exceptionella situationer | Läge | Verksamhetsbeslut: nationellt, region eller enhet. Texten säger inte vilken nivå | Andra exceptionella situationer än ett oproportionellt stort antal ansökningar. Texten ger inga exempel. Gäller bara företrädare för ensamkommande barn |
| `KOMPLEX` | Komplext ärende | Ärende | Ärendet | Komplexa faktiska eller rättsliga omständigheter |
| `SÖKFÖRS` | Sökandens försummelse | Ärende | Ärendet | Förseningen kan uppenbart och enbart hänföras till att sökanden inte fullgjort sina skyldigheter enligt APR art. 9 |
| `MÅNGAÄR` | Många ärenden samtidigt | Läge | Omfördelningsstaten | Ett stort antal ärenden behöver kontrolleras samtidigt (omfördelning) |
| `TEKNIK` | Tekniska problem | Läge | System eller medlemsstat (nationell kontinuitetsplan) | Allvarliga tekniska problem. Förlängningen används för att genomföra nationella kontinuitetsplaner |
| `PLÖTSL` | Plötslig tillströmning | Läge | Medlemsstaten, under den period som anmälts | Plötslig tillströmning vid sök och räddning. Anmäls till kommissionen och övriga medlemsstater |
| `DRIFT` | Driftsavbrott | Läge | Nationell åtkomstpunkt | Driftsavbrott i en nationell åtkomstpunkt (DubliNet) |
| `BILAT` | Bilateral överenskommelse | Läge | Två medlemsstater | Medlemsstaterna har ingått en bilateral administrativ överenskommelse enligt AMMR 53.1 b |
| `KRIS` | Kris eller force majeure | EU-beslut | Medlemsstaten. Rådets beslut riktas till staten och texten begränsar inte undantagen geografiskt | Rådets genomförandebeslut godkänner undantaget för medlemsstaten (krisförordningen art. 4) |
| `KRISANSV` | Ansvarig stat i kris | EU-beslut | Den ansvariga medlemsstaten | Den ansvariga staten står inför kris eller force majeure och tillämpar krisförordningen art. 12 |

## Startpunkter och händelser

| Kod * | Betydelse * |
|-------|-------------|
| `S-OMHÄND` | Personen omhändertas vid yttre gräns, landsätts eller infinner sig vid gränsövergångsställe |
| `S-OMHÄNDT` | Personen omhändertas inom territoriet |
| `S-LANDS` | Landsättning efter sök- och räddningsinsats |
| `S-OLAGL` | Olaglig vistelse konstateras |
| `S-BIOTAG` | Biometriska uppgifter har tagits |
| `S-HINDSLUT` | Hälsorelaterade hinder har undanröjts |
| `S-TSKYDD` | Registrering som tillfälligt skyddad |
| `S-GJORD` | Ansökan görs (APR art. 26) |
| `S-REG` | Ansökan registreras (APR art. 27) |
| `S-INL` | Ansökan lämnas in (APR art. 28) |
| `S-INLANSV` | Ansökan lämnas in i den ansvariga staten efter överföring (APR art. 28.2) |
| `S-TRÄFF` | Träff i Eurodac eller VIS |
| `S-FÖRVAR` | Personen tas i förvar |
| `S-MOTTFR` | Framställan om övertagande tas emot |
| `S-MOTTAV` | Avisering om återtagande tas emot |
| `S-GODT` | Framställan om övertagande godtas, uttryckligen eller tyst (AMMR 40.8) |
| `S-BEKR` | Avisering om återtagande bekräftas, uttryckligen eller tyst (AMMR 41.4) |
| `S-SLUTBESL` | Slutligt beslut om överklagande eller omprövning med suspensiv verkan |
| `S-SUSPSLUT` | Överklagandet har inte längre suspensiv verkan |
| `S-UNDERR` | Den ansvariga staten underrättas om avvikande, motstånd eller medicinska hinder |
| `S-TILLG` | Personen blir tillgänglig för myndigheterna igen |
| `S-SLUTGR` | Beslut i gränsförfarandet för asyl har blivit slutligt |
| `S-INFOBEG` | Begäran om information tas emot |
| `S-OMFINFO` | Omfördelningsstaten tar emot information om omfördelning |
| `S-OMFBEKR` | Omfördelningsstaten bekräftar omfördelningen |
| `S-UTFÄRD` | Sökandehandlingen utfärdas |
| `S-BEVILJ` | Internationellt skydd eller humanitär status beviljas (nationell vidarebosättning) |
| `S-EJSTANNA` | Personen har inte längre rätt att stanna kvar och tillåts inte stanna kvar |
| `S-DELGIV` | Beslutet delges |
| `H-ÅTERTKLAR` | Återtagandeförfarandet är slutfört, eller fristerna för överföring enligt AMMR art. 46 har löpt ut |
| `H-FÖRSTBESL` | Ett första beslut i sak har fattats |
| `H-KRISSLUT` | Den ansvariga staten står inte längre inför krisen eller force majeure-situationen |
| `H-SKYDDSLUT` | Det tillfälliga skyddet upphör |
| `H-EJSTANNA` | Rätten att stanna kvar upphör |
| `H-SVARFÖRS` | Svaret på begäran om information har kommit (förseningens längd) |
| `H-DOMSUSP` | Domstolen har beslutat om suspensiv verkan |
