---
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
  längd        ordinarie längd (värde, enhet), eller null när texten inte anger någon längd
  tidsangivelse  texten när längd är null, till exempel "så snart som möjligt"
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
|-----|------|-------------|------|-----------|
| `FRIHETSB` | Frihetsberövad | Överföringen har inte kunnat verkställas därför att personen varit frihetsberövad | Ärende | [F-AMMR-46](#f-ammr-46) |
| `AVVIK` | Avvikit | Personen eller en familjemedlem som ska överföras tillsammans med personen har avvikit | Ärende | [F-AMMR-46](#f-ammr-46) |
| `MOTST` | Fysiskt motstånd | Personen eller familjemedlemmen motsätter sig fysiskt överföringen | Ärende | [F-AMMR-46](#f-ammr-46) |
| `AVSIKT` | Avsiktligt olämplig | Personen eller familjemedlemmen ser avsiktligt till att tillståndet inte medger överföringen | Ärende | [F-AMMR-46](#f-ammr-46) |
| `MEDICIN` | Medicinska krav | Personen eller familjemedlemmen uppfyller inte de medicinska kraven för överföringen | Ärende | [F-AMMR-46](#f-ammr-46) |
| `TILLGÄNG` | Åter tillgänglig | Personen blir tillgänglig igen och mindre än tre månader återstår av sexmånadersfristen | Ärende | [F-AMMR-46](#f-ammr-46) |
| `SUSP` | Suspensiv verkan | Domstolen har beviljat suspensiv verkan vid överklagande eller omprövning av överföringsbeslutet (AMMR 43.3) | Ärende | [F-AMMR-46](#f-ammr-46), [F-AMMR-67-11](#f-ammr-67-11) |
| `SUSPBEG` | Begärd suspensiv verkan | Personen har begärt suspensiv verkan och domstolen har ännu inte beslutat | Ärende | [F-AMMR-46](#f-ammr-46) |
| `FÖRVAR` | Förvar | Personen hålls i förvar enligt AMMR art. 44 | Ärende | [F-AMMR-39](#f-ammr-39), [F-AMMR-40](#f-ammr-40), [F-AMMR-41A](#f-ammr-41a), [F-AMMR-46](#f-ammr-46) |
| `FÖRVSEN` | Senare förvar | Förvaret började senare än vid registreringen. Används tillsammans med FÖRVAR | Ärende | [F-AMMR-39](#f-ammr-39), [F-AMMR-41A](#f-ammr-41a) |
| `TRÄFF` | Träff i Eurodac eller VIS | Träff på uppgifter enligt Eurodac art. 22 eller 24, eller träff i VIS | Ärende | [F-AMMR-39](#f-ammr-39), [F-AMMR-40](#f-ammr-40) |
| `BRÅDSK` | Brådskande svar | Anmodande stat har begärt brådskande svar eftersom ansökan registrerats efter beslut om nekad inresa eller återvändande (AMMR 39.2) | Ärende | [F-AMMR-40](#f-ammr-40) |
| `UNDANH` | Undanhållna uppgifter | Den anmodade staten har vid informationsutbyte undanhållit uppgifter som visar att den är ansvarig | Ärende | [F-AMMR-39](#f-ammr-39) |
| `UAM` | Ensamkommande barn | Sökanden är ett ensamkommande barn och det bedöms vara för barnets bästa | Ärende | [F-AMMR-39](#f-ammr-39) |
| `ÅTERTPÅG` | Återtagande pågår | Personen har ansökt i en annan medlemsstat inom perioden och ett återtagande pågår när perioden löper ut | Ärende | [F-AMMR-37](#f-ammr-37) |
| `MERUTRED` | Mer utredning | Övertygande bevisning visar att ytterligare undersökningar ger mer exakt information | Ärende | [F-AMMR-IR10](#f-ammr-ir10) |
| `OMPRÖV` | Begäran om omprövning | Anmodande stat begär omprövning efter avslag eller icke-bekräftelse | Ärende | [F-AMMR-40](#f-ammr-40) |
| `HÄLSA` | Hälsohinder | Biometrin kan inte tas på grund av åtgärder för att skydda personens hälsa eller folkhälsan | Ärende | [F-EUR-15](#f-eur-15), [F-EUR-22](#f-eur-22), [F-EUR-23](#f-eur-23), [F-EUR-24](#f-eur-24), [F-EUR-20](#f-eur-20), [F-EUR-26](#f-eur-26) |
| `GRÄNS72` | Mer än 72 timmar vid gränsen | Person enligt Screening art. 5.1 a, som omfattas av Eurodac art. 23.1 och 23.4, har fysiskt uppehållit sig vid den yttre gränsen i mer än 72 timmar | Ärende | [F-SCR-8-3](#f-scr-8-3) |
| `ANNMYND` | Ansökan hos annan myndighet | Ansökan gjordes hos en myndighet som tar emot men inte registrerar ansökningar, till exempel Polismyndigheten vid screening (APR 27.3) | Ärende | [F-APR-27](#f-apr-27) |
| `GRÄNS` | Gränsförfarande | Ansökan prövas i gränsförfarandet för asyl | Ärende | [F-APR-28](#f-apr-28) |
| `EFTERF` | Efterföljande ansökan | Ansökan är en efterföljande ansökan enligt APR art. 3.19 och prövas först i en förhandsprövning (art. 55) | Ärende | [F-APR-35-1](#f-apr-35-1), [F-APR-35-4](#f-apr-35-4) |
| `PÅSKYND` | Påskyndat förfarande | En grund i APR art. 42.1 eller 42.3 är tillämplig | Ärende | [F-APR-35-4](#f-apr-35-4) |
| `SENANS` | Sen ansökan efter återvändandebeslut | Ansökan gjordes först efter sju arbetsdagar från att beslutet om återvändande mottogs, sökanden var informerad om följderna och inga nya relevanta faktorer har framkommit (APR 38.1 e) | Ärende | [F-APR-35-1](#f-apr-35-1) |
| `NEKAPÅSK` | Beslut med kortare överklagandefrist | Beslut att neka prövning, eller avslag som implicit återkallad, ogrundad eller uppenbart ogrundad när en grund i APR 42.1 eller 42.3 gällde | Ärende | [F-APR-67-7](#f-apr-67-7) |
| `SÅRBAR` | Särskilda behov | Nödvändigt stöd kan inte ges till sökande med särskilda mottagandebehov eller behov av särskilda förfarandegarantier, eller det finns medicinska skäl | Ärende | [F-APR-35-3](#f-apr-35-3), [F-APR-51-2](#f-apr-51-2) |
| `OMFÖRD` | Omfördelad | Personen har omfördelats enligt AMMR 67.11 till en stat som tillämpar gränsförfarandet | Ärende | [F-APR-51-2](#f-apr-51-2) |
| `ANSVSTAT` | Utfärdad av ansvarig stat | Sökandehandlingen utfärdas av den ansvariga medlemsstaten | Ärende | [F-APR-29-9](#f-apr-29-9) |
| `OSÄKURSPR` | Uppskjutet ärende | Osäkra förhållanden i ursprungslandet som väntas vara tillfälliga gör att beslut inte rimligen kan fattas i tid | Ärende | [F-APR-35-4](#f-apr-35-4) |
| `TSKYDD` | Tillfälligt skydd består | Det tillfälliga skyddet varar fortfarande | Ärende | [F-EUR-29-9](#f-eur-29-9) |
| `MASSINFL` | Högt tryck | Oproportionellt stort antal ansökningar inom samma tid, så att fristen inte kan hållas. Inte kris, inget EU-beslut | Läge | [F-AMMR-23](#f-ammr-23), [F-APR-23](#f-apr-23), [F-APR-27](#f-apr-27), [F-APR-28](#f-apr-28), [F-APR-35-1](#f-apr-35-1), [F-APR-35-4](#f-apr-35-4), [F-RCD-27](#f-rcd-27) |
| `EXCEPT` | Andra exceptionella situationer | Andra exceptionella situationer än ett oproportionellt stort antal ansökningar. Texten ger inga exempel. Gäller bara företrädare för ensamkommande barn | Läge | [F-AMMR-23](#f-ammr-23), [F-APR-23](#f-apr-23), [F-RCD-27](#f-rcd-27) |
| `KOMPLEX` | Komplexitet | Komplexa faktiska eller rättsliga omständigheter, eller särskilt komplicerad granskning | Ärende | [F-AMMR-67-9](#f-ammr-67-9), [F-APR-35-1](#f-apr-35-1), [F-APR-35-4](#f-apr-35-4), [F-APR-35-3](#f-apr-35-3) |
| `SÖKFÖRS` | Sökande ej fullgjort | Förseningen kan uppenbart och enbart hänföras till att sökanden inte fullgjort sina skyldigheter enligt APR art. 9 | Ärende | [F-APR-35-1](#f-apr-35-1), [F-APR-35-4](#f-apr-35-4) |
| `MÅNGAÄR` | Många ärenden samtidigt | Ett stort antal ärenden behöver kontrolleras samtidigt (omfördelning) | Läge | [F-AMMR-67-9](#f-ammr-67-9) |
| `TEKNIK` | Tekniska problem | Allvarliga tekniska problem. Förlängningen används för att genomföra nationella kontinuitetsplaner | Läge | [F-EUR-15](#f-eur-15), [F-EUR-22](#f-eur-22), [F-EUR-23](#f-eur-23), [F-EUR-24](#f-eur-24), [F-EUR-26](#f-eur-26) |
| `PLÖTSL` | Plötslig tillströmning | Plötslig tillströmning vid sök och räddning. Anmäls till kommissionen och övriga medlemsstater | Läge | [F-EUR-24](#f-eur-24) |
| `DRIFT` | Driftsavbrott | Driftsavbrott i en nationell åtkomstpunkt (DubliNet) | Läge | [F-AMMR-39](#f-ammr-39), [F-AMMR-40](#f-ammr-40), [F-AMMR-41A](#f-ammr-41a), [F-AMMR-41B](#f-ammr-41b) |
| `BILAT` | Bilateral överenskommelse | Medlemsstaterna har ingått en bilateral administrativ överenskommelse enligt AMMR 53.1 b | Läge | [F-AMMR-39](#f-ammr-39), [F-AMMR-40](#f-ammr-40), [F-AMMR-41A](#f-ammr-41a), [F-AMMR-41B](#f-ammr-41b) |
| `KRIS` | Kris eller force majeure | Rådets genomförandebeslut godkänner undantaget för medlemsstaten (krisförordningen art. 4) | EU-beslut | [F-AMMR-39](#f-ammr-39), [F-AMMR-40](#f-ammr-40), [F-AMMR-41A](#f-ammr-41a), [F-AMMR-41B](#f-ammr-41b), [F-AMMR-46](#f-ammr-46), [F-AMMR-69-2](#f-ammr-69-2), [F-APR-27](#f-apr-27), [F-APR-51-2](#f-apr-51-2), [F-RET-4-2](#f-ret-4-2) |
| `KRISANSV` | Ansvarig stat i kris | Den ansvariga staten står inför kris eller force majeure och tillämpar krisförordningen art. 12 | EU-beslut | [F-AMMR-46](#f-ammr-46) |

## Startpunkter och händelser

| Kod | Betydelse |
|-----|-----------|
| `S-OMHÄND` | Personen omhändertas vid yttre gräns, landsätts eller infinner sig vid gränsövergångsställe |
| `S-OMHÄNDT` | Personen omhändertas inom territoriet |
| `S-LANDS` | Landsättning efter sök- och räddningsinsats |
| `S-OLAGL` | Olaglig vistelse konstateras |
| `S-BIOTAG` | Biometriska uppgifter har tagits |
| `S-HINDSLUT` | Hälsorelaterade hinder har undanröjts |
| `S-TSKYDD` | Registrering som tillfälligt skyddad |
| `S-GJORD` | Ansökan görs (APR art. 26) |
| `S-INFOMOTT` | Den registrerande myndigheten tar emot information om en ansökan som gjorts hos en annan myndighet (APR art. 27.3) |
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
| `S-KOMPFR` | Den bidragande staten tar emot en framställan om frivillig ansvarskompensation (AMMR 63.1–63.2, 69.1) |
| `S-KOMPBEG` | Den bidragande staten tar emot en begäran om obligatorisk ansvarskompensation efter årets slut (AMMR 63.5) |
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

`S-` är en startpunkt som en frist räknas från. `H-` är en händelse som avslutar en frist eller en spärr.

---

## AMMR, genomförandeförordning 2025/2055 och krisförordningen art. 12

### F-AMMR-23

**Företrädare för ensamkommande barn (ansvar).** 15 arbetsdagar från `S-INL`. Källa: AMMR art. 23.2 b. Process: Ansvar → Ansvar.

Följd om fristen passeras: Ingen följd angiven.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `MASSINFL` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) | Oförändrad | Myndigheten beslutar | — | Som fristen | AMMR 23.2 tredje st. | 13 |
| `EXCEPT` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) | Oförändrad | Myndigheten beslutar | — | Som fristen | AMMR 23.2 tredje st. | 13 |

### F-AMMR-39

**Framställan om övertagande.** 2 månader från `S-REG`. Källa: AMMR art. 39.1. Process: Registrering → Ansvar.

Följd om fristen passeras: Registreringsstaten blir ansvarig (39.1 tredje st.).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `TRÄFF` | Förkortning | 1 månad | `S-TRÄFF` | Gäller direkt | — | Som fristen | AMMR 39.1 andra st. | FK3 |
| `FÖRVAR` | Förkortning | 2 veckor | `S-REG` | Gäller direkt | **Oklart:** Har ingen ny ansökan registrerats räknas fristen från träffen i Eurodac | Personen ska friges (45.4). Den ordinarie fristen gäller sedan igen | AMMR 45.1 första st. | FK5 |
| `FÖRVAR` + `FÖRVSEN` | Förkortning | 1 vecka | `S-FÖRVAR` | Gäller direkt | — | Personen ska friges (45.4). Den ordinarie fristen gäller sedan igen | AMMR 45.1 andra st. | FK6 |
| `UNDANH` | Förlängning | till `H-SVARFÖRS` | Oförändrad | Gäller direkt | Förlängningen är lika lång som svaret på begäran om information försenats (51.5) | Som fristen | AMMR 51.5 | 14 |
| `KRIS` | Förlängning | 4 månader | `S-REG` | Rådsbeslut | **Oklart:** Texten anger 4 månader från registreringen. Den säger inte vad som gäller vid träff (1 månad) | Krisstaten blir ansvarig (Kris 12.3) | Kris 12.2 a | K2 |
| `UAM` | Följd uteblir | till `H-FÖRSTBESL` | Oförändrad | Myndigheten beslutar | Staten bedömer att det är för barnets bästa. Särskilt vid art. 26, 27 och 34 | Som fristen | AMMR 39.1 fjärde st. | — |
| `BILAT` | Förkortning | enligt avtal | Oförändrad | Avtal | — | Som fristen | AMMR 53.1 b | FK9 |
| `DRIFT` | Ingen påverkan | — | Oförändrad | Gäller direkt | Fristen får inte skjutas upp under avbrottet. Översändandeloggen visar tidpunkten | Som fristen | 2025/2055 art. 6.3 | — |

### F-AMMR-40

**Svar på framställan om övertagande.** 1 månad från `S-MOTTFR`. Källa: AMMR art. 40.1. Process: Ansvar → Ansvar.

Följd om fristen passeras: Tyst godkännande, framställan anses godtagen (40.8).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `TRÄFF` | Förkortning | 2 veckor | Oförändrad | Gäller direkt | — | Som fristen | AMMR 40.2 | FK4 |
| `BRÅDSK` | Förkortning | 1 vecka | Oförändrad | Annan stat | Anmodande stat anger svarsfristen, minst en vecka. Går det inte ska svar ges inom två veckor (40.7). **Oklart:** Fiktionen i 40.8 nämner bara två veckor. Det är oklart om tystnad redan efter den kortare fristen räknas som godtagande | Som fristen | AMMR 39.2, 40.7 | — |
| `FÖRVAR` | Förkortning | 1 vecka | Oförändrad | Gäller direkt | — | Tyst godkännande (45.2) | AMMR 45.2 | FK7 |
| `KRIS` | Förlängning | 2 månader | Oförändrad | Rådsbeslut | — | Krisstaten blir ansvarig (Kris 12.3) | Kris 12.2 b | K3 |
| `OMPRÖV` | Ingen påverkan | — | Oförändrad | Gäller direkt | En begäran om omprövning förlänger inte fristerna i 40.1 och 40.7 | Som fristen | 2025/2055 art. 9.2 | — |
| `BILAT` | Förkortning | enligt avtal | Oförändrad | Avtal | — | Som fristen | AMMR 53.1 b | FK9 |
| `DRIFT` | Ingen påverkan | — | Oförändrad | Gäller direkt | — | Som fristen | 2025/2055 art. 6.3 | — |

### F-AMMR-41A

**Avisering om återtagande.** 2 veckor från `S-TRÄFF`. Källa: AMMR art. 41.1. Process: Eurodac → Ansvar.

Följd om fristen passeras: Den ansvariga statens skyldighet att återta påverkas inte (41.1).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `FÖRVAR` | Förkortning | 2 veckor | `S-REG` | Gäller direkt | **Oklart:** Har ingen ny ansökan registrerats räknas fristen från träffen, alltså samma frist som ordinarie | Personen ska friges (45.4). Den ordinarie fristen gäller sedan igen | AMMR 45.1 första st. | FK5 |
| `FÖRVAR` + `FÖRVSEN` | Förkortning | 1 vecka | `S-FÖRVAR` | Gäller direkt | — | Personen ska friges (45.4). Den ordinarie fristen gäller sedan igen | AMMR 45.1 andra st. | FK6 |
| `KRIS` | Förlängning | 1 månad | Oförändrad | Rådsbeslut | **Oklart:** Kris 12.3 anger ingen följd för punkt c | Som fristen | Kris 12.2 c | K4 |
| `BILAT` | Förkortning | enligt avtal | Oförändrad | Avtal | — | Som fristen | AMMR 53.1 b | FK9 |
| `DRIFT` | Ingen påverkan | — | Oförändrad | Gäller direkt | — | Som fristen | 2025/2055 art. 6.3 | — |

### F-AMMR-41B

**Bekräftelse av avisering om återtagande.** 2 veckor från `S-MOTTAV`. Källa: AMMR art. 41.3. Process: Ansvar → Ansvar.

Följd om fristen passeras: Tyst bekräftelse (41.4).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `KRIS` | Förlängning | 1 månad | Oförändrad | Rådsbeslut | **Oklart:** Det är oklart om tyst bekräftelse enligt 41.4 gäller efter den förlängda fristen | Som fristen | Kris 12.2 c | K5 |
| `BILAT` | Förkortning | enligt avtal | Oförändrad | Avtal | — | Som fristen | AMMR 53.1 b | FK9 |
| `DRIFT` | Ingen påverkan | — | Oförändrad | Gäller direkt | — | Som fristen | 2025/2055 art. 6.3 | — |

### F-AMMR-42

**Beslut om överföring.** 2 veckor från `S-GODT` eller `S-BEKR`. Källa: AMMR art. 42.1. Process: Ansvar → Ansvar.

Följd om fristen passeras: Ingen följd angiven. Hålls personen i förvar ska den friges (45.4).

Inga åtgärder. Fristen kan inte förlängas, förkortas eller frysas.

### F-AMMR-46

**Överföring.** 6 månader från `S-GODT` eller `S-BEKR`. Källa: AMMR art. 46.1. Process: Ansvar → Ansvar.

Följd om fristen passeras: Den ansvariga staten befrias och ansvaret övergår till den överförande staten (46.2).

Varianter: ÖVERT eller ÅTERT avgör startpunkten (S-GODT eller S-BEKR). UT eller IN avgör om Sverige äger fristen eller bevakar den. Varianterna ändrar inte åtgärderna.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `FRIHETSB` | Förlängning | högst 1 år | Oförändrad | Myndigheten beslutar | **Oklart:** Texten säger inte om förlängningen till ett år kan kombineras med förlängningen till tre år | Som fristen | AMMR 46.2 | 15a–15d |
| `AVVIK` | Förlängning | högst 3 år | `S-UNDERR` | Myndigheten beslutar | Underrättelse till den ansvariga staten utan dröjsmål och inom sexmånadersperioden (2025/2055 art. 28.2–28.3) | Som fristen | AMMR 46.2 | 16a–16d |
| `MOTST` | Förlängning | högst 3 år | `S-UNDERR` | Myndigheten beslutar | Underrättelse till den ansvariga staten utan dröjsmål och inom sexmånadersperioden (2025/2055 art. 28.2–28.3) | Som fristen | AMMR 46.2 | 16a–16d |
| `AVSIKT` | Förlängning | högst 3 år | `S-UNDERR` | Myndigheten beslutar | Underrättelse till den ansvariga staten utan dröjsmål och inom sexmånadersperioden (2025/2055 art. 28.2–28.3) | Som fristen | AMMR 46.2 | 16a–16d |
| `MEDICIN` | Förlängning | högst 3 år | `S-UNDERR` | Myndigheten beslutar | Underrättelse till den ansvariga staten utan dröjsmål och inom sexmånadersperioden (2025/2055 art. 28.2–28.3) | Som fristen | AMMR 46.2 | 16a–16d |
| `TILLGÄNG` | Förlängning | 3 månader | `S-TILLG` | Gäller direkt | **Oklart:** Texten hänvisar till perioden i punkt 1 (sex månader). Den säger inte om regeln också gäller när en förlängd frist närmar sig slutet | Som fristen | AMMR 46.2 andra st. | — |
| `SUSP` | Frysning | 6 månader på nytt | `S-SLUTBESL` | Domstol | — | Som fristen | AMMR 46.1 | 17a–17d |
| `SUSPBEG` | Uppskjutande | till `H-DOMSUSP` | Oförändrad | Domstol | Överföring får inte verkställas förrän domstolen beslutat, inom en månad. Fristen löper under tiden. Avslås begäran blir det ingen ny startpunkt | Som fristen | AMMR 43.3 | — |
| `FÖRVAR` | Förkortning | 5 veckor | Oförändrad | Gäller direkt | — | Personen ska friges (45.4). Den ordinarie fristen gäller sedan igen | AMMR 45.3 a | FK8 |
| `FÖRVAR` + `SUSP` | Frysning | 5 veckor på nytt | `S-SUSPSLUT` | Domstol | — | Personen ska friges (45.4). Den ordinarie fristen gäller sedan igen | AMMR 45.3 b | 18a–18d |
| `KRIS` | Förlängning | 1 år | Oförändrad | Rådsbeslut | — | Krisstaten blir ansvarig (Kris 12.3) | Kris 12.2 d | K6a–K6b |
| `KRIS` + `SUSP` | Frysning | 1 år på nytt | `S-SLUTBESL` | Domstol | — | Krisstaten blir ansvarig (Kris 12.3) | Kris 12.2 d | K7a–K7b |
| `KRISANSV` | Uppskjutande | till `H-KRISSLUT`, högst 1 år | Oförändrad | Rådsbeslut | Överföring verkställs inte förrän den ansvariga staten inte längre är i kris, om den inte samtycker | Den ansvariga staten befrias, ansvaret övergår till den överförande staten (Kris 12.4) | Kris 12.4 | K10a–K10b |

### F-AMMR-37

**Ansvarets upphörande efter gränsförfarandet.** 15 månader från `S-SLUTGR`. Källa: AMMR art. 37.2. Process: Gränsförfarande → Ansvar.

Följd om fristen passeras: Skyldigheterna enligt 36.1 upphör. En senare ansökan är en ny ansökan.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `ÅTERTPÅG` | Förlängning | till `H-ÅTERTKLAR` | Oförändrad | Gäller direkt | — | Som fristen | AMMR 37.3 | — |

### F-AMMR-IR10

**Svar på begäran om information (beroende person, familj till ensamkommande barn).** 2 veckor från `S-INFOBEG`. Källa: 2025/2055 art. 10.2, 11.4. Process: Ansvar → Ansvar.

Följd om fristen passeras: Ingen följd angiven. Texten säger "ska sträva efter".

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `MERUTRED` | Förlängning | +2 veckor (totalt 4 veckor) | Oförändrad | Myndigheten beslutar | Den anmodade staten informerar om att ytterligare två veckor behövs. Fristerna i AMMR 39.1 och 40.1 förlängs inte (11.5) | Som fristen | 2025/2055 art. 10.2, 11.4 | — |

### F-AMMR-67-9

**Besked från omfördelningsstaten.** 1 vecka från `S-OMFINFO`. Källa: AMMR art. 67.9. Process: Solidaritet → Solidaritet.

Följd om fristen passeras: Tyst bekräftelse, skyldighet att omfördela (67.9 sista st.).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `KOMPLEX` | Förlängning | högst 2 veckor | Oförändrad | Myndigheten beslutar | Meddela den gynnade staten inom den första veckan (2025/2055 art. 19) | Som fristen | AMMR 67.9 tredje st. | S1 |
| `MÅNGAÄR` | Förlängning | högst 2 veckor | Oförändrad | Myndigheten beslutar | Meddela via DubliNet med exakt period, även till EU-solidaritetssamordnaren och asylbyrån (2025/2055 art. 19.2) | Som fristen | AMMR 67.9 tredje st. | S1 |

### F-AMMR-67-10

**Beslut om överföring vid omfördelning.** 1 vecka från `S-OMFBEKR`. Källa: AMMR art. 67.10. Process: Solidaritet → Solidaritet.

Följd om fristen passeras: Ingen följd angiven.

Inga åtgärder. Fristen kan inte förlängas, förkortas eller frysas.

### F-AMMR-67-11

**Överföring vid omfördelning.** 4 veckor från `S-OMFBEKR`. Källa: AMMR art. 67.11. Process: Solidaritet → Solidaritet.

Följd om fristen passeras: Ingen följd angiven. 67.13 hänvisar inte till 46.2.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `SUSP` | Frysning | 4 veckor på nytt | `S-SLUTBESL` | Domstol | — | Som fristen | AMMR 67.11 | S2 |

### F-AMMR-69-2

**Svar på framställan om frivillig ansvarskompensation.** 30 dagar från `S-KOMPFR`. Källa: AMMR art. 69.2. Process: Solidaritet → Ansvar.

Följd om fristen passeras: Ingen följd angiven. Tystnad räknas inte som godtagande.

Startpunkt: Gäller det frivilliga spåret (63.1–63.2). Den bidragande staten får godta ett lägre antal. Ansvarskompensation får bara gälla ansökningar där fristen i art. 39.1 inte har löpt ut (63.8 c).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `KRIS` | Ingen påverkan | — | Oförändrad | Rådsbeslut | Vid kris används samma förfarande och samma frist (Kris 9.3) | Som fristen | Kris 9.3 | — |

### F-AMMR-63-5

**Obligatorisk ansvarskompensation efter årets slut.** Ingen fast längd (så snart som möjligt) från `S-KOMPBEG`. Källa: AMMR art. 63.5. Process: Solidaritet → Ansvar.

Följd om fristen passeras: Ingen följd angiven. Skyldigheten att ta ansvar kvarstår.

Startpunkt: Den bidragande staten har inte genomfört sina utfästa omfördelningar vid årets slut. Upp till det utfästa antalet. Ansvarskompensation får bara gälla ansökningar där fristen i art. 39.1 inte har löpt ut (63.8 c).

Inga åtgärder. Fristen kan inte förlängas, förkortas eller frysas.

---

## Screening

### F-SCR-8-3

**Screening vid yttre gräns.** 7 dagar från `S-OMHÄND`. Källa: Screening art. 8.3. Process: Screening → Screening.

Följd om fristen passeras: Screeningen avslutas ändå och personen hänvisas vidare (18.5).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `GRÄNS72` | Förkortning | 4 dagar | Oförändrad | Gäller direkt | **Oklart:** Startpunkten för de fyra dagarna anges inte. Texten säger att screeningen ska genomföras därefter | Som fristen | Screening 8.3 andra st. | FK1 |

### F-SCR-8-4

**Screening inom territoriet.** 3 dagar från `S-OMHÄNDT`. Källa: Screening art. 8.4. Process: Screening → Screening.

Följd om fristen passeras: Screeningen avslutas ändå och personen hänvisas vidare (18.5).

Inga åtgärder. Fristen kan inte förlängas, förkortas eller frysas.

---

## Eurodac

### F-EUR-15

**Biometri för sökande till Eurodac.** 72 timmar från `S-REG` eller `S-BIOTAG`. Källa: Eurodac art. 15.1. Process: Registrering → Eurodac.

Följd om fristen passeras: Skyldigheten kvarstår (15.1 andra st.).

Varianter: 15.1 a räknas från registreringen, 15.1 b (ansökan vid gränsövergångsställe eller transitzon) från att biometrin togs.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `TEKNIK` | Förlängning | +högst 48 timmar (totalt högst 120 timmar) | Oförändrad | Myndigheten beslutar | — | Som fristen | Eurodac 15.2 andra st. | 4, 10 |
| `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | — | Som fristen | Eurodac 15.2 | 11 |

### F-EUR-22

**Biometri vid irreguljär gränspassage.** 72 timmar från `S-OMHÄND`. Källa: Eurodac art. 22.2. Process: Screening → Eurodac.

Följd om fristen passeras: Skyldigheten kvarstår (22.5).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `TEKNIK` | Förlängning | +högst 48 timmar (totalt högst 120 timmar) | Oförändrad | Myndigheten beslutar | — | Som fristen | Eurodac 22.6 andra st. | 3 |
| `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | — | Som fristen | Eurodac 22.6 | 6 |

### F-EUR-23

**Biometri vid olaglig vistelse.** 72 timmar från `S-OLAGL`. Källa: Eurodac art. 23.2. Process: Screening → Eurodac.

Följd om fristen passeras: Skyldigheten kvarstår (23.4).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `TEKNIK` | Förlängning | +högst 48 timmar (totalt högst 120 timmar) | Oförändrad | Myndigheten beslutar | — | Som fristen | Eurodac 23.5 andra st. | 5 |
| `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | — | Som fristen | Eurodac 23.5 | 6 |

### F-EUR-24

**Biometri efter sök och räddning.** 72 timmar från `S-LANDS`. Källa: Eurodac art. 24.2. Process: Screening → Eurodac.

Följd om fristen passeras: Skyldigheten kvarstår (24.4).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `TEKNIK` | Förlängning | +högst 48 timmar (totalt högst 120 timmar) | Oförändrad | Myndigheten beslutar | — | Som fristen | Eurodac 24.5 andra st. | 1 |
| `PLÖTSL` | Förlängning | +högst 48 timmar (totalt högst 120 timmar) | Oförändrad | Myndigheten beslutar | Anmälan till kommissionen och övriga medlemsstater. Gäller under den period som anges i anmälan, högst en månad | Som fristen | Eurodac 24.6 | 2 |
| `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | — | Som fristen | Eurodac 24.5 | 6 |

### F-EUR-20

**Biometri vid nationell vidarebosättning.** 72 timmar från `S-BEVILJ`. Källa: Eurodac art. 20.1. Process: Eurodac → Eurodac.

Följd om fristen passeras: Skyldigheten kvarstår (20.2).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | — | Som fristen | Eurodac 20.3 | 23 |

### F-EUR-26

**Biometri vid tillfälligt skydd.** 10 dagar från `S-TSKYDD`. Källa: Eurodac art. 26.2. Process: Eurodac → Eurodac.

Följd om fristen passeras: Skyldigheten kvarstår (26.3). Tillämpas från 12 juni 2029 (63.2).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `TEKNIK` | Förlängning | +högst 48 timmar | Oförändrad | Myndigheten beslutar | — | Som fristen | Eurodac 26.4 andra st. | 22 |
| `HÄLSA` | Frysning | 48 timmar | `S-HINDSLUT` | Gäller direkt | — | Som fristen | Eurodac 26.4 | 23 |

### F-EUR-29-9

**Lagring vid tillfälligt skydd.** 1 år från `S-TSKYDD`. Källa: Eurodac art. 29.9. Process: Eurodac → Eurodac.

Följd om fristen passeras: Uppgifterna raderas automatiskt (29.10).

Startpunkt: Från att rådets genomförandebeslut om tillfälligt skydd träder i kraft.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `TSKYDD` | Förlängning | till `H-SKYDDSLUT` | Oförändrad | Gäller direkt | Förlängs med ett år i taget | Som fristen | Eurodac 29.9 | 24 |

---

## APR och krisförordningen art. 10–11

### F-APR-23

**Företrädare för ensamkommande barn (asyl).** 15 arbetsdagar från `S-GJORD`. Källa: APR art. 23.2 b. Process: Registrering → Registrering.

Följd om fristen passeras: Ingen följd angiven.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `MASSINFL` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) | Oförändrad | Myndigheten beslutar | — | Som fristen | APR 23.3 | 8 |
| `EXCEPT` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) | Oförändrad | Myndigheten beslutar | — | Som fristen | APR 23.3 | 8 |

### F-APR-27

**Registrering av ansökan.** 5 dagar från `S-GJORD`. Källa: APR art. 27.1. Process: Registrering → Registrering.

Följd om fristen passeras: Ingen följd angiven.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `MASSINFL` | Förlängning | 15 dagar | Oförändrad | Gäller direkt | — | Som fristen | APR 27.5 | 7 |
| `KRIS` | Förlängning | 4 veckor | Oförändrad | Rådsbeslut | Vid kris enligt art. 1.4 a bara under perioden i det ursprungliga rådsbeslutet (Kris 10.4). Personer med särskilda mottagandebehov och barn med familj registreras först (10.2) | Som fristen | Kris 10.1 | K1 |
| `ANNMYND` | Förlängning | 5 dagar | `S-INFOMOTT` | Gäller direkt | Den mottagande myndigheten underrättar utan dröjsmål och senast inom tre arbetsdagar från att ansökan gjordes (F-APR-27-3). **Oklart:** Texten säger inte vad som gäller om underrättelsen kommer efter tre arbetsdagar | Som fristen | APR 27.3 | — |

### F-APR-27-3

**Underrättelse från myndighet som inte registrerar.** 3 arbetsdagar från `S-GJORD`. Källa: APR art. 27.3. Process: Registrering → Registrering.

Följd om fristen passeras: Ingen följd angiven.

Inga åtgärder. Fristen kan inte förlängas, förkortas eller frysas.

### F-APR-28

**Inlämnande av ansökan.** 21 dagar från `S-REG`. Källa: APR art. 28.1. Process: Registrering → Registrering.

Följd om fristen passeras: Implicit återkallelse om sökanden utan godtagbara skäl inte lämnat in (41.1 a). Myndigheten får skjuta upp beslutet (41.4).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `MASSINFL` | Förlängning | högst 2 månader | Oförändrad | Gäller direkt | Sökanden får en bokad tid senast två månader från registreringen | Som fristen | APR 28.5 | 12 |
| `GRÄNS` | Förkortning | 5 dagar | Oförändrad | Gäller direkt | **Oklart:** Efter omfördelning räknas fristen från ankomsten till omfördelningsstaten. Texten säger inte om 41.1 a gäller femdagarsfristen | Gränsförfarandet påverkas inte (51.1) | APR 51.1 | FK2 |

### F-APR-29-9

**Sökandehandlingens giltighet.** 12 månader från `S-UTFÄRD`. Källa: APR art. 29.9. Process: Registrering → Asylförfarande.

Följd om fristen passeras: Handlingen slutar gälla. Giltigheten ger inte i sig rätt att stanna kvar.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `ANSVSTAT` | Förlängning | till `H-EJSTANNA` | Oförändrad | Gäller direkt | — | Som fristen | APR 29.9 | 9 |

### F-APR-35-1

**Upptagandeprövning.** 2 månader från `S-INL`. Källa: APR art. 35.1. Process: Registrering → Asylförfarande.

Följd om fristen passeras: Uttryckligen ingen följd. Ansökan blir inte prövningsbar (35.1 tredje st.).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `MASSINFL` | Förlängning | +högst 2 månader (totalt högst 4 månader) | Oförändrad | Myndigheten beslutar | — | Som fristen | APR 35.2 | 19 |
| `KOMPLEX` | Förlängning | +högst 2 månader (totalt högst 4 månader) | Oförändrad | Myndigheten beslutar | — | Som fristen | APR 35.2 | 19 |
| `SÖKFÖRS` | Förlängning | +högst 2 månader (totalt högst 4 månader) | Oförändrad | Myndigheten beslutar | — | Som fristen | APR 35.2 | 19 |
| `EFTERF` | Ingen påverkan | — | Oförändrad | Gäller direkt | Förhandsprövningen (art. 55) har ingen egen frist och ryms inom två månader. Samma frist gäller om prövning nekas (art. 38.2) | Som fristen | APR 35.1, 38.2, 55 | — |
| `SENANS` | Förkortning | 10 arbetsdagar | Oförändrad | Gäller direkt | **Oklart:** Startpunkten anges inte uttryckligen | Som fristen | APR 35.1 andra st., 38.1 e | FK10 |

### F-APR-35-4

**Prövning i sak.** 6 månader från `S-INL` eller `S-INLANSV`. Källa: APR art. 35.4. Process: Registrering → Asylförfarande.

Följd om fristen passeras: Ingen följd angiven.

Startpunkt: S-INLANSV gäller när sökanden överförts enligt AMMR (35.6).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `MASSINFL` | Förlängning | +högst 6 månader (totalt högst 12 månader) | Oförändrad | Myndigheten beslutar | — | Som fristen | APR 35.5 | 20 |
| `KOMPLEX` | Förlängning | +högst 6 månader (totalt högst 12 månader) | Oförändrad | Myndigheten beslutar | — | Som fristen | APR 35.5 | 20 |
| `SÖKFÖRS` | Förlängning | +högst 6 månader (totalt högst 12 månader) | Oförändrad | Myndigheten beslutar | — | Som fristen | APR 35.5 | 20 |
| `PÅSKYND` | Förkortning | 3 månader | Oförändrad | Gäller direkt | — | Som fristen | APR 35.3, 42 | FK11 |
| `EFTERF` | Förkortning | 3 månader | Oförändrad | Gäller direkt | Prövningen ska påskyndas när prövning inte nekas (42.1 g). För underåriga 42.3 c. Byte till ordinarie prövning vid komplexitet (42.2) eller särskilda behov (21.2) | Som fristen | APR 42.1 g, 35.3 | — |
| `OSÄKURSPR` | Uppskjutande | högst 21 månader | Oförändrad | Myndigheten beslutar | Översyn av ursprungslandet minst var fjärde månad. Sökanden informeras om skälen. Kommissionen och asylbyrån informeras | Som fristen | APR 35.7 | — |

### F-APR-35-3

**Påskyndat prövningsförfarande.** 3 månader från `S-INL`. Källa: APR art. 35.3. Process: Registrering → Asylförfarande.

Följd om fristen passeras: Ingen följd angiven.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `KOMPLEX` | Förfarandebyte | 6 månader | Oförändrad | Myndigheten beslutar | Prövningen fortsätter enligt 35.4. Sökanden underrättas. **Oklart:** Texten säger inte om sex månader räknas från inlämnandet eller från bytet. Hänvisningen till 35.4 talar för inlämnandet | Som fristen | APR 42.2 | — |
| `SÅRBAR` | Förfarandebyte | 6 månader | Oförändrad | Myndigheten beslutar | **Oklart:** Som ovan | Som fristen | APR 21.2 | — |

### F-APR-51-2

**Gränsförfarandet för asyl.** 12 veckor från `S-REG`. Källa: APR art. 51.2. Process: Registrering → Gränsförfarande.

Följd om fristen passeras: Sökanden tillåts resa in, utom när 2024/1349 art. 4 tar vid.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `OMFÖRD` | Förlängning | 16 veckor | Oförändrad | Gäller direkt | Får inte kombineras med `KRIS` | Som fristen | APR 51.2 tredje st. | 21 |
| `KRIS` | Förlängning | +högst 6 veckor (totalt högst 18 veckor) | Oförändrad | Rådsbeslut | Får inte kombineras med `OMFÖRD` | Som fristen | Kris 11.1 | K8 |
| `SÅRBAR` | Förfarandebyte | 6 månader | Oförändrad | Myndigheten beslutar | Sökanden tillåts resa in och prövas i ordinarie förfarande. Gäller också grunderna i 53.2 a och e | Som fristen | APR 53.2, Kris 11.7, 11.9 | — |

### F-APR-67-7

**Överklagandefrist.** 3 veckor från `S-DELGIV`. Källa: APR art. 67.7 b, UtlL 14:1 a. Process: Asylförfarande → Asylförfarande.

Följd om fristen passeras: Ingen följd angiven.

Startpunkt: Svensk längd. APR: minst två veckor, högst en månad. UtlL 14:1 a räknar från att den som överklagar fick del av beslutet.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `NEKAPÅSK` | Förkortning | 1 vecka | Oförändrad | Gäller direkt | Svensk längd (UtlL 14:1 a). APR: minst 5, högst 10 dagar | Som fristen | APR 67.7 a, UtlL 14:1 a | FK13 |

---

## Mottagandedirektivet

### F-RCD-27

**Företrädare för ensamkommande barn (mottagande).** 15 arbetsdagar från `S-GJORD`. Källa: Mottagandedirektivet art. 27.1 b. Process: Registrering → Registrering.

Följd om fristen passeras: Ingen följd angiven.

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `MASSINFL` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) | Oförändrad | Myndigheten beslutar | Åtgärderna i beredskapsplanen (art. 32) räcker inte. Kommissionen och asylbyrån underrättas. Upp till 50 barn per företrädare | Som fristen | Mottagandedirektivet 27.1 | 8, 13 |
| `EXCEPT` | Förlängning | +10 arbetsdagar (totalt 25 arbetsdagar) | Oförändrad | Myndigheten beslutar | Kommissionen och asylbyrån underrättas | Som fristen | Mottagandedirektivet 27.1 | 8, 13 |

---

## Gränsförfarandet för återvändande (2024/1349)

### F-RET-4-2

**Gränsförfarandet för återvändande.** 12 veckor från `S-EJSTANNA`. Källa: 2024/1349 art. 4.2. Process: Gränsförfarande → Återvändande vid gräns.

Följd om fristen passeras: Återvändandet fortsätter enligt direktiv 2008/115/EG (4.4).

| Attribut | Typ | Ny frist | Ny startpunkt | Utlöses | Krav | Följd | Källa | Tidigare rad |
|----------|-----|----------|---------------|---------|------|-------|-------|--------------|
| `KRIS` | Förlängning | +högst 6 veckor (totalt högst 18 veckor) | Oförändrad | Rådsbeslut | Gäller vid kris, inte vid force majeure | Som fristen | 2024/1349 art. 6.1 | K9 |

---

## Från arbetssidan till modellen

| Tidigare rad | Frist | Attribut |
|--------------|-------|----------|
| 1 | [F-EUR-24](#f-eur-24) | TEKNIK |
| 2 | [F-EUR-24](#f-eur-24) | PLÖTSL |
| 3 | [F-EUR-22](#f-eur-22) | TEKNIK |
| 4 | [F-EUR-15](#f-eur-15) | TEKNIK |
| 5 | [F-EUR-23](#f-eur-23) | TEKNIK |
| 6 | [F-EUR-22](#f-eur-22) | HÄLSA |
| 6 | [F-EUR-23](#f-eur-23) | HÄLSA |
| 6 | [F-EUR-24](#f-eur-24) | HÄLSA |
| 7 | [F-APR-27](#f-apr-27) | MASSINFL |
| 8 | [F-APR-23](#f-apr-23) | MASSINFL, EXCEPT |
| 8 | [F-RCD-27](#f-rcd-27) | MASSINFL, EXCEPT |
| 9 | [F-APR-29-9](#f-apr-29-9) | ANSVSTAT |
| 10 | [F-EUR-15](#f-eur-15) | TEKNIK |
| 11 | [F-EUR-15](#f-eur-15) | HÄLSA |
| 12 | [F-APR-28](#f-apr-28) | MASSINFL |
| 13 | [F-AMMR-23](#f-ammr-23) | MASSINFL, EXCEPT |
| 13 | [F-RCD-27](#f-rcd-27) | MASSINFL, EXCEPT |
| 14 | [F-AMMR-39](#f-ammr-39) | UNDANH |
| 15a–15d | [F-AMMR-46](#f-ammr-46) | FRIHETSB |
| 16a–16d | [F-AMMR-46](#f-ammr-46) | AVVIK, MOTST, AVSIKT, MEDICIN |
| 17a–17d | [F-AMMR-46](#f-ammr-46) | SUSP |
| 18a–18d | [F-AMMR-46](#f-ammr-46) | FÖRVAR + SUSP |
| 19 | [F-APR-35-1](#f-apr-35-1) | MASSINFL, KOMPLEX, SÖKFÖRS |
| 20 | [F-APR-35-4](#f-apr-35-4) | MASSINFL, KOMPLEX, SÖKFÖRS |
| 21 | [F-APR-51-2](#f-apr-51-2) | OMFÖRD |
| 22 | [F-EUR-26](#f-eur-26) | TEKNIK |
| 23 | [F-EUR-20](#f-eur-20) | HÄLSA |
| 23 | [F-EUR-26](#f-eur-26) | HÄLSA |
| 24 | [F-EUR-29-9](#f-eur-29-9) | TSKYDD |
| S1 | [F-AMMR-67-9](#f-ammr-67-9) | KOMPLEX, MÅNGAÄR |
| S2 | [F-AMMR-67-11](#f-ammr-67-11) | SUSP |
| K1 | [F-APR-27](#f-apr-27) | KRIS |
| K2 | [F-AMMR-39](#f-ammr-39) | KRIS |
| K3 | [F-AMMR-40](#f-ammr-40) | KRIS |
| K4 | [F-AMMR-41A](#f-ammr-41a) | KRIS |
| K5 | [F-AMMR-41B](#f-ammr-41b) | KRIS |
| K6a–K6b | [F-AMMR-46](#f-ammr-46) | KRIS |
| K7a–K7b | [F-AMMR-46](#f-ammr-46) | KRIS + SUSP |
| K8 | [F-APR-51-2](#f-apr-51-2) | KRIS |
| K9 | [F-RET-4-2](#f-ret-4-2) | KRIS |
| K10a–K10b | [F-AMMR-46](#f-ammr-46) | KRISANSV |
| FK1 | [F-SCR-8-3](#f-scr-8-3) | GRÄNS72 |
| FK2 | [F-APR-28](#f-apr-28) | GRÄNS |
| FK3 | [F-AMMR-39](#f-ammr-39) | TRÄFF |
| FK4 | [F-AMMR-40](#f-ammr-40) | TRÄFF |
| FK5 | [F-AMMR-39](#f-ammr-39) | FÖRVAR |
| FK5 | [F-AMMR-41A](#f-ammr-41a) | FÖRVAR |
| FK6 | [F-AMMR-39](#f-ammr-39) | FÖRVAR + FÖRVSEN |
| FK6 | [F-AMMR-41A](#f-ammr-41a) | FÖRVAR + FÖRVSEN |
| FK7 | [F-AMMR-40](#f-ammr-40) | FÖRVAR |
| FK8 | [F-AMMR-46](#f-ammr-46) | FÖRVAR |
| FK9 | [F-AMMR-39](#f-ammr-39) | BILAT |
| FK9 | [F-AMMR-40](#f-ammr-40) | BILAT |
| FK9 | [F-AMMR-41A](#f-ammr-41a) | BILAT |
| FK9 | [F-AMMR-41B](#f-ammr-41b) | BILAT |
| FK10 | [F-APR-35-1](#f-apr-35-1) | SENANS |
| FK11 | [F-APR-35-4](#f-apr-35-4) | PÅSKYND |
| FK12 | — | Ingår som fristen F-APR-51-2 (12 veckor). Gränsförfarandet är ett eget förfarande, inte en förkortning av en löpande frist |
| FK13 | [F-APR-67-7](#f-apr-67-7) | NEKAPÅSK |
| FK14 | — | Frivillig avresa högst 15 dagar (2024/1349 art. 4.5) är en egen frist utan åtgärder. Jämförelsen med 2008/115/EG (7–30 dagar) är ingen åtgärd |

Modellen har 35 frister, 86 åtgärder och 41 åtgärdsattribut.
