# Tidsfristtjänsten: översikt

Detaljer finns i [krav.md](krav.md), [design.md](design.md) och [testfall.md](testfall.md).

---
## 1. Vad är det?

En tjänst som håller reda på **tidsfrister i ärenden**. Ett handläggningsstöd berättar, via Eventströmmar, vad som har hänt i ett ärende. Tjänsten räknar ut när fristerna går ut, varnar innan, och säger vad som händer när en frist passeras.

Tjänsten har ingen inbyggd kunskap om en viss lag. Allt sådant är **konfiguration**: kalender, beräkningsregler, vilka frister som finns, vem som äger dem och hur de kan ändras. Den konfiguration som finns nu är EU:s migrationspakt och svensk rätt.

![Tidsfristtjänsten i korthet](diagrams/oversikt.svg)

Källa: [`oversikt.pu`](diagrams/oversikt.pu)

---

## 2. Fem begrepp

| Begrepp | Vad det är | Exempel |
|---------|------------|---------|
| **Mall** | Beskrivningen av en frist: längd, vad den räknas från, vad som uppfyller den, vad som händer om den passeras | `F-AMMR-46` Överföring: 6 månader från godtagandet |
| **Frist** | En mall som används i ett ärende. Har start, slut och status | Ärende A-1: överföring senast 2027-09-01 |
| **Händelse** | Något som har hänt i ärendet. Kan starta, uppfylla eller starta om en frist | `S-GODT` framställan godtogs, `E-ÖVERFÖRD` personen överfördes |
| **Åtgärdsattribut** | Ett skäl till att en frist ändras. Mallen har en meny över vad varje skäl gör | `AVVIK` personen har avvikit: fristen blir högst 3 år |
| **Följd** | Vad som händer när en frist passeras, i en av tio kategorier | Ansvaret övergår till den andra staten |

**Ett exempel från början till slut:**

| När | Klienten skickar | Tjänsten gör |
|-----|------------------|--------------|
| 1 mars | Skapa `F-AMMR-46`, startpunkt `S-GODT` | Räknar ut slutet: 1 september |
| 10 maj | Attribut `AVVIK` | Skapar en ny frist på högst 3 år som väntar på underrättelsen `S-UNDERR` |
| 15 maj | Händelse `S-UNDERR` | Den nya fristen startar och slutar 15 maj 2030. Den gamla blir ersatt |
| 9 maj 2030 | — | Varnar: 7 dagar kvar |
| 15 maj 2030, dagens slut | — | Fristen har passerats. Följd: ansvaret övergår |

Klienten behöver inte räkna någonting själv. Den rapporterar vad som har hänt, och tjänsten räknar.

---

## 3. Vad tjänsten kan

| Förmåga | I korthet |
|---------|-----------|
| **Räkna slut** | Enligt regler i konfigurationen: händelsedagen räknas inte, helgdagar flyttar slutet, minst två arbetsdagar (1182/71), timmar från nästa hela timme, bakåträknade frister. Varje beräkning förklaras i steg |
| **Ändra frister** | Förlänga, förkorta, frysa (ny frist från en ny startpunkt), skjuta upp, byta förfarande, låta följden vänta, gälla till en händelse. Tak och kombinationer som inte är tillåtna kontrolleras |
| **Kedjor** | En frist som ersätts eller förkortas hänger ihop med sin föregångare. En förkortad frist kan "återgå" till den ordinarie |
| **Processer** | Regler för vad som händer vid en händelse, till exempel att förvarsprocessen startar och stoppar klockor |
| **Räknare** | Summerar tid över flera perioder mot ett tak, till exempel sammanlagd tid i förvar |
| **Bevakning** | Varnar när en viss tid återstår. Visar nivå (normal, varning, utgången) och egenskap (förlängd, förkortad, fryst …) |
| **Efterhandsregistrering** | En händelse kan registreras i efterhand. Fristerna räknas från när den inträffade, och en följd som visar sig fel återkallas |
| **Referenser** | En frist kan kopplas till valfria identiteter (processlista, aktivitet, flöde, roll) som klienterna söker och prenumererar på. Varje id har en text i en katalog |
| **Egna mallar** | En verksamhetsadministratör kan lägga upp mallar i tjänsten som utkast, publicera dem och avveckla dem. Varje version sparas |
| **Språk** | All text finns på svenska och engelska. Loggen sparas som kod och parametrar och visas på valt språk |
| **Statistik** | Varje ändring blir en statistikhändelse med två tider. Ett statistiksystem frågar efter läget nu, historik och nyckeltal. En dygnsräkning görs en gång per dygn. Ärende-id ersätts med pseudonymer |

En frist har tre egenskaper som hålls isär:

- **Status:** var den är i sin livscykel. Till exempel väntar, löper, uppfylld, utgången, ersatt.
- **Nivå:** hur nära slutet den är just nu. Normal, varning eller utgången.
- **Egenskap:** hur den har ändrats. Förlängd, förkortad, fryst, uppskjuten eller öppen.

---

## 4. Arkitektur
Handläggningsstöd (Handläggare och Ärendesystem) skickar händelser till Kafka Eventströmmar. Tidsfrist-service prenumererar på dem, tolkar dem och talar med Tidsfrist-applikationen, databasen och andra handläggningsstöd. SYG (Screening Yttre Gräns) skriver direkt i databasen eller via en tjänst. Skiss: [`arkitektur.pu`](diagrams/arkitektur.pu). Kraven finns i [krav.md, avsnitt 9b](krav.md) och designen i [design.md, avsnitt 10.8](design.md).
| Del | Ansvar |
|-----|--------|
| **Kafka Eventströmmar** | Sprider händelser mellan system. Formatet specas separat (`dossId`, `ärendeId`, egenskaper för tidsfrist) |
| **Tidsfrist-service** | Tar emot händelser, tolkar dem till åtgärder, skickar varningar, följder och ändringar till de som har fristen, och läser och skriver databasen |
| **Tidsfrist-applikation** | Tidsfristinstanser, krisberedskap, upptäckta fel, översikt och hälsostatus, högt tryck |
| **Databas** | Frister, åtgärder och larm, och kommandologgen |
| **Andra handläggningsstöd** | Mottagning, Förvar, Överklagande och Domstol, Statistik: får meddelanden om fristerna de har |

Kärnan, som räknar frister, har fyra lager.

| Lager | Ansvar | Vet om lagring? |
|-------|--------|:---:|
| **Konfiguration** | Läser och kontrollerar YAML-filerna. Ger mallar, kalender, regler och texter | Nej |
| **Motor** | All logik för frister. Ett ärende i minnet. Ingen nätverkskod, ingen databas | Nej |
| **Kommandon** | Det enda sättet att ändra ett ärende: `create`, `adhoc`, `attribute`, `event`, `advance`. JSON in, JSON ut | Nej |
| **Tjänst** | Behörighet, dubblettskydd, lås, lagring, schemaläggning (`tick`) och utskick (outbox) | Ja |
Lagren beror bara nedåt. Motorn kan därför köras och testas helt utan databas, och samma kommandon fungerar i båda fallen.
### En händelse genom tjänsten
```text
Handläggningsstöd ──► Eventströmmar ──► Tidsfrist-service
             1. Tolka händelsen till en åtgärd (INT-03)
             2. Får avsändaren göra den? Ägare och behörighet (INT-09, INT-21)
             3. Har händelse-id använts? Ja: ge det sparade resultatet (INT-04)
             4. Återskapa ärendet från loggen i en ny motor, i den ordning sakerna inträffade (INT-05)
             5. Tillämpa åtgärden
             6. Spara i en transaktion: loggen, ögonblicksbilden, nästa tidpunkt, nya meddelanden i outboxen
             7. Skicka ändringen till alla som har fristen (INT-22)
```
Misslyckas ett steg sparas ingenting. Python-versionen gör steg 2 till 6 för kommandon från klientsystem. Tolkningen av händelser och spridningen är inte byggda.
### Tre designval som är bra att känna till

1. **Kommandologgen är sanningen.** Ärendets tillstånd byggs alltid om från loggen. Ögonblicksbilden i databasen används bara för sökning och schemaläggning. Det gör tillståndet reproducerbart, och en bugg kan rättas genom att återskapa ärendet från loggen igen.
2. **Klockan går bara framåt.** Varje ärende har en klocka. Händelser i efterhand flyttar inte tillbaka den, utan räknas från när de inträffade. Schemaläggaren flyttar klockan för ärenden där något är på tur.
3. **En frist pausas aldrig.** Frysning betyder att en ny frist räknas från en ny startpunkt. Så säger rättsakterna, och det gör modellen enkel: en frist har alltid en start och ett slut.

---

## 5. Konfiguration: det som ändras utan kod

| Fil | Innehåll | Ändras när |
|-----|----------|-----------|
| `config/settings.yaml` | Version, standardland och standardspråk, varningsgränser, fillistor | Ny fil eller ny standard |
| `config/jurisdictions/se.yaml` | Tidszon, veckoslut, helgdagar (regler, inte listor), nationell beräkningsregel |     Nytt år |
| `config/frameworks/eu-pact/time_limits.yaml` | 35 mallar med åtgärdsmenyer, koder och beräkningsregler | **Genereras** från fristmodellen i kunskapsbasen |
| `config/frameworks/eu-pact/overrides.yaml` | Det tjänsten behöver utöver fristmodellen: följdkategori, stopphändelser, varningsgräns | En mall behöver kompletteras |
| `config/processes/detention.yaml` | Förvar: 9 mallar, 2 räknare och regler per händelse | En process läggs till eller ändras |
| `config/clients.yaml` | Vilka mallar, händelser, attribut och ärenden varje klientsystem får använda, och vem som får hantera mallar | Ett system läggs till |
| `config/catalogs.yaml` | Id för processlistor, aktiviteter, flöden och roller, med texter | Ett id läggs till |
| `config/reference_types.yaml`, `consequence_categories.yaml`, `labels/*.yaml` | Referenstyper, följdkategorier, texter | Sällan |

Konfigurationen kontrolleras när den läses in. Ett fel i en mall stoppar starten med ett tydligt meddelande. Varje ärende sparar vilken konfigurationsversion det skapades med.


---

## 8. Läs vidare

| Dokument | Innehåll |
|----------|----------|
| [krav.md](krav.md) | Krav med källor i rättsakterna, och öppna frågor |
| [ui-krav.md](ui-krav.md) | Krav på gränssnittet, med skisser |
| [design.md](design.md) | Detaljerad design: kedjor, beräkning, åtgärder, bevakning, tabeller, gränssnitt, med diagram |
| [forvar-analys.md](forvar-analys.md) | Förvar: varför det är komplext och hur applikationen hanterar det, med förslag på hur verksamhetens beslutsträd hålls utanför |
| [testfall.md](testfall.md) | Testfallen steg för steg och spårbarhet mot kraven (genererad) |
|  |  |
