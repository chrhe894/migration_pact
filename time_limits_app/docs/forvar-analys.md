# Förvar: komplexiteten och hur applikationen hanterar den
Dokumentet förklarar varför förvar är det svåraste området för tidsfristapplikationen, och hur applikationen hanterar det eller bör hantera det. Det bygger på det som finns i kunskapsbasen ([Förvar, beslutskatalog](../../docs/shared/detention/decision-catalogue.md) och reglerna i utlänningslagen kap. 10 och 16:4) och på förvarsprocessen i konfigurationen (`config/processes/detention.yaml`). Verksamhetens eget beslutsträd har jag inte sett. Det som sägs om det är därför förslag.
---
## 1. Kort svar
**Ja, mekanismen klarar komplexiteten.** Förvar är en process av beslutshändelser där varje händelse kan starta, stoppa, ersätta, förlänga eller räkna samman flera frister. Motorn är byggd för det: flera klockor samtidigt, regler per händelse och räknare för sammanlagd tid.

**Men det är inte färdigt, och tre saker är inte avgjorda:**
1. Av tolv förvarsgrunder är fem modellerade (FG-01, 03, 04, 09b och 11). Av 35 beslutshändelser finns åtta händelsekoder.
2. Verksamhetens beslutsträd, som översätter interna beslutskoder till händelserna, finns inte i applikationen. Det är tänkt att ligga utanför den öppna modellen (se avsnitt 4).
3. Två juridiska frågor har inget svar i lagtexten: om tid på olika grunder ska räknas samman, och om en ny grund startar en ny prövningsfrist. Applikationen lagrar båda tolkningarna men verksamheten måste välja.
---
## 2. Varför förvar är svårt
**Flera klockor löper samtidigt för samma person.** Katalogen har sju klockor, K1 till K7:

| Klocka | Vad den mäter | Följd när den löper ut |
|--------|---------------|------------------------|
| K1 | Längsta tid per grund | Frigivning, eller ett förlängningsbeslut |
| K2 | Ny prövning av förvaret, 2 månader (barn i säkerhetsärende 1 månad) | Beslutet upphör att gälla |
| K3 | Domstolens avgörande, 15 dagar (21 vid särskilda skäl) | Beslutet upphör efter 21 dagar |
| K4 | Frister i ansvarsförfarandet (framställan, svar, beslut, överföring 5 veckor) | Frigivning |
| K5 | Total sammanhängande tid i förvar | Underlag för sammanräkning och tak |
| K6 | Uppsikt, 6 månader | Beslutet upphör |
| K7 | Tolvveckorsperioden i återvändandegränsförfarandet | Förvaret upphör |

**Grunden bestämmer taket.** Det finns tolv grunder (FG-01 till FG-12) med olika längsta tid: 4 veckor, 12 veckor, 12 månader, 6 plus 12 månader och för barn 72 timmar plus 72 timmar. Beslutstypen (vuxen eller barn, sökande eller inte) avgör vilken paragraf som gäller, och inte alla kombinationer av typ och kod är tillåtna.

**Händelser i andra ärenden ändrar förvaret.** När personen slutar vara sökande, till exempel vid ett avslag som får verkställas (BH-14) eller en återkallad ansökan (BH-16), upphör 10:3-grunderna. Förvaret får då inte fortsätta på den gamla grunden. Det krävs ett nytt beslut, och med det en ny K1. Beviljas uppehållstillstånd (BH-15) ska förvaret upphävas i samma beslut. Händelserna kommer från asyl-, ansvars- och återvändandeprocesserna, inte från förvaret.

**Ett beslut ger flera effekter.** Ett förvarsbeslut (BH-03) ersätter ett interimistiskt beslut, startar en ny K1 för grunden, startar eller startar om K2 och startar K5 om den inte redan löper. Effekterna kan vara att starta, stoppa, ersätta, starta om, förlänga, räkna samman, byta beslutsfattare eller frige.

**Missade frister ger rättsföljd av sig själva.** Beslutet upphör (10:19, 16:4) eller personen ska friges (AMMR art. 45.4). Ett missat larm eller en felräknad frist kan därför innebära ett olagligt frihetsberövande.

**Tolkningsfrågor.** Lagtexten säger inte om tid på olika grunder räknas samman för vuxna, och inte om en ny grund startar en ny K2 ([öppen fråga](../../docs/shared/detention/open_questions/aggregation-of-detention-time.md)). Taket för barn i säkerhetsärende räknas däremot uttryckligen sammanlagt.

**Lagändringar.** Från 17 oktober 2027 ersätter förordning 2026/2280 EU-ramen för FG-09, med bland annat ett tak på 24 månader. Från 1 december 2027 ändras paragrafnumren i utlänningslagen. Vilken version som gäller beror på datumet.

**Verksamhetens beslutsträd.** Det är stort, och det avgör vilken beslutskod som motsvarar vilken händelse, med vilken grund och typ.
---
## 3. Så hanterar applikationen det i dag
![Förvar, tre lager](diagrams/forvar-lager.svg)
Källa: [`forvar-lager.pu`](diagrams/forvar-lager.pu)

| Svårighet | Hur motorn hanterar den | Läge |
|-----------|-------------------------|------|
| Flera klockor samtidigt | En frist per klocka, skapad från en mall. K1 per grund, K2, K3, och räknare för K5 | Byggt för K1, K2, K3, K5 och barn i säkerhetsärende. K4 finns som ansvarsfrister, K6 och K7 inte i förvarsprocessen |
| Grunden bestämmer taket | En mall per grund (`FV-K1-FG-xx`) och villkor på händelsens data (`ground`, `applicant`, `child`, `security`) | Byggt för FG-01, 03, 04, 09b och 11. Sju grunder saknas |
| Typ och kod | Typen uttrycks som data (`applicant`, `child`) | Ej byggt: kontroll av tillåtna kombinationer av typ och kod |
| Ett beslut ger flera effekter | Ordnade operationer per händelse: `stop`, `start`, `restart`, `attribute`, `open`, `close`, `extend_cap`, `emit` | Byggt |
| Ersättning vid ny grund | Ny K1 startas och gamla K1 markeras som ersatta | Byggt |
| Förlängning (FG-09: 6 plus 12 månader) | Åtgärdsattribut som lägger till tid med tak | Byggt |
| Händelser i andra ärenden | Samma händelseström. Händelsekoderna finns i förvarsprocessen | Delvis: åtta händelsekoder. BH-14, BH-15, BH-16 och flera andra saknas |
| Automatisk rättsföljd | Följdkategorier (`PROHIBITION`, `CEASES`) och `on_expiry`, som ger en ny händelse | Byggt |
| Varning i god tid | Bevakning med varningsgräns och nivå per frist | Byggt |
| Bakdaterade beslut | Tid då det inträffade och tid för registrering. Ärendet byggs om från loggen | Delvis: i registreringsordning (ÖF-13, INT-05) |
| Sammanräkning | Räknare som lagrar tid per grund och sammanlagd tid | Byggt. Vilken tolkning som gäller är inte avgjort |
| Lagändringar över tid | Konfigurationsversion per ärende | Delvis: regler saknar giltighetsdatum |
| Beslutsfattare byts (BH-30) | Ej modellerat. Ägare per mall (INT-21) är något annat | Ej byggt |
| Verksamhetens beslutsträd | Se avsnitt 4 | Ej byggt |
---
## 4. Verksamhetens beslutsträd: förslag
Det finns två olika saker som ofta blandas ihop:
- **Vad lagen säger händer** när en viss beslutshändelse inträffar. Det är öppet, och det är det vi modellerar.
- **Vilken beslutskod som motsvarar vilken händelse**, med grund och typ. Det är verksamhetsspecifikt och är det som trädet gör.

Förslaget är att hålla isär dem så att applikationen bara tar emot färdiga beslutshändelser:

| Alternativ | Beskrivning | Bedömning |
|------------|-------------|-----------|
| A. Ärendesystemet eller en processmotor översätter | Ärendesystemet eller en beslutstabell (DMN i Camunda) översätter kod och läge till en beslutshändelse med data, innan den når Eventströmmar | Renast. Applikationen ser aldrig interna koder. Kräver att trädet kan uttryckas där |
| B. Översättningstabell i Tidsfrist-service | En intern konfigurationsfil översätter kod till händelse, och ligger utanför den öppna modellen | Bra om ärendesystemet inte kan skicka händelserna. Filen är verksamhetsspecifik |
| C. Applikationen implementerar trädet | Trädets logik byggs in i regler eller kod | Avråds. Det blir stort, svårt att underhålla och svårt att granska |

A eller B, beroende på var trädet finns. I båda fallen är kontraktet detsamma: en beslutshändelse (BH) med data. Ett förslag på data, hämtat från katalogen och förvarsprocessen: grund (FG), typ eller ålder, sökande ja eller nej, säkerhetsärende ja eller nej, beslutsfattare, tid då det inträffade och förvarsbeslutets id.

### Det som ändå krävs av applikationen
1. **Regelordning.** När flera regler passar en händelse ska de tillämpas i en angiven ordning, och reglerna ska skrivas så att alla träffar gäller (inte bara den första). Det behöver framgå av kraven.
2. **Giltighetsdatum.** Regler och mallar får ett datum från vilket de gäller. Beslutets datum avgör vilken version som används.
3. **Okänd kod är ett fel.** En händelse som inte känns igen får aldrig leda till att inget händer. Den ska bli ett upptäckt fel med larm (INT-07).
4. **Spårbarhet.** Varje frist som skapas eller ändras bär vilken händelse, vilken regel och vilket lagrum som orsakade den.
5. **Rättelser.** Ett beslut som ändras eller upphävs ska backa sina effekter. Loggen och uppspelningen klarar det, men uppspelningen måste använda den regelversion som gällde.
6. **Test utan det riktiga trädet.** Konstruerade fall för varje beslutshändelse och varje grund, så att inget internt behöver delas.
7. **Intern konfiguration.** Den interna delen läggs ovanpå den öppna och ändrar den inte.
---
## 5. Hur frågan kan besvaras
Om du får frågan om vi kan hantera förvarskomplexiteten:
- **Ja på principen.** Förvar är en process av händelser som ändrar flera klockor, och det är den modell vi har byggt. Fem av tolv grunder och åtta händelsekoder finns i dag, med flera klockor, ersättning, förlängning, sammanräkning och automatisk rättsföljd.
- **Det som återstår är kartläggning, inte ny teknik.** Resterande grunder och beslutshändelser ska modelleras på samma sätt. Det går att göra öppet, utifrån lagen.
- **Verksamhetens träd är en separat fråga.** Det ligger i ett översättningslager utanför applikationen, och applikationen behöver bara ett fast kontrakt för vad en beslutshändelse innehåller.
- **Två frågor kräver ett juridiskt beslut från verksamheten:** sammanräkningen över grunder och när K2 startar om vid ny grund.
- **Det som kan gå fel** är att en händelse inte kommer fram eller översätts fel. Därför är okänd kod, spårbarhet och varning i god tid viktigare än någon enskild regel.
---
## 6. Det som återstår
Prioriterad ordning:
1. Fastställ kontraktet för en beslutshändelse (vilka fält).
2. Modellera de sju grunder och de händelser som saknas (BH-01 till BH-45), öppet och utifrån lagen.
3. Lägg in kraven om regelordning, giltighetsdatum, okänd kod och spårbarhet i [krav.md](krav.md).
4. Kontroll av tillåtna kombinationer av typ och kod.
5. Låt verksamheten besluta om sammanräkning och K2 vid ny grund.
6. Scenarier för varje beslutshändelse och grund, med konstruerade fall.
7. Besluta var översättningen av beslutskoder ska ligga (A eller B).
---
## Källor
- [Förvar, beslutskatalog och händelsematris](../../docs/shared/detention/decision-catalogue.md)
- [Sammanräkning av förvarstid](../../docs/shared/detention/open_questions/aggregation-of-detention-time.md)
- [`config/processes/detention.yaml`](../config/processes/detention.yaml)
- [krav.md](krav.md), avsnitt 9b, och [design.md](design.md), avsnitt 10.8
