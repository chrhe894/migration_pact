# Krav: gränssnitt för tidsfristtjänsten

Dokumentet beskriver ett gränssnitt där användare ser, söker, skapar och ändrar tidsfrister, och där verksamheten lägger upp egna mallar. Gränssnittet är inte byggt. Tjänsten har stöd för det mesta (se kolumnen *Tjänsten*), och det som saknas står i avsnitt 12.

Dokumentet är ett utkast att pröva sig fram med. Begreppen i avsnitt 3 är arbetsdefinitioner.

Översikt över tjänsten: [oversikt.md](oversikt.md). Tjänstens krav: [krav.md](krav.md), där avsnitt 8c beskriver stödet för gränssnittet.

**Nivå:** **Ska** behövs i första versionen. **Bör** behövs men kan vänta. **Kan** är en idé.
**Tjänsten:** **Finns** betyder att tjänsten har stödet. **Delvis** och **Saknas** förklaras i avsnitt 11.

---

## 1. Användare

| Roll | Gör | Ser |
|------|-----|-----|
| **Handläggare** | Skapar frister i sina ärenden, registrerar händelser, lägger på åtgärdsattribut | Sina ärenden och frister, bevakning |
| **Verksamhetsadministratör** | Lägger upp och publicerar mallar, fyller i kataloger (aktiviteter, flöden) | Alla mallar och kataloger |
| **Granskare** | Följer upp, exporterar, granskar historik | Allt, bara läsrätt |
| **Systemförvaltare** | Klientsystem, prenumerationer, konfigurationsversion | Teknisk status |

---

## 2. Principer

1. **Id och text visas alltid tillsammans.** Gränssnittet visar texten först och id:t som sekundär text, till exempel "Ansökan lämnas in (S-INL)". Ett id utan text visas med id:t och en markering "okänt id".
2. **Gränssnittet räknar aldrig själv.** Slutdatum, varningar och följder kommer från tjänsten. Gränssnittet visar dem och förklarar dem med tjänstens beräkningssteg.
3. **Allt går att spåra.** Varje ändring visar vem, när och varför.
4. **Mallar i konfigurationen är skrivskyddade.** De kommer från fristmodellen i kunskapsbasen. Egna mallar läggs upp i gränssnittet och får versioner.
5. **Svenska och engelska.** Användaren väljer språk. Alla texter kommer från tjänsten.

---

## 3. Begrepp (arbetsdefinitioner)

Förslagen nedan används tills begreppen är fastställda (öppen fråga ÖF-18 i krav.md).

| Begrepp | Förslag | I tjänsten |
|---------|---------|------------|
| **Processlista** | Ett större område i ärendets livscykel, till exempel Registrering eller Ansvar | Referenserna `domain_start` och `domain_end`, katalogen `domains` |
| **Processteg** | Ett steg i en processlista, till exempel "Framställan om övertagande" | Finns inte än. Kan bli en katalog med `parent` = processlistan |
| **Aktivitet** | Något som en handläggare eller ett system utför, med början och slut, till exempel "Registrera ansökan" | Referenserna `activity_start` och `activity_end`, katalogen `activities` |
| **Flöde** | En väg genom processen: ordinarie flöde eller ett alternativt flöde, till exempel vid sårbarhet eller kris | Referenserna `flow_start` och `flow_end`, katalogen `flows` |
| **Händelse** | Något som inträffar vid en tidpunkt och som tjänsten får veta. Händelser startar, stoppar och startar om frister | Startpunkter (`S-…`) och händelser (`E-…`, `H-…`, `BH-…`) |
| **Åtgärdsattribut** | Ett skäl till att en frist ändras, till exempel "Avvikit" | Attribut (`AVVIK`) |
| **Åtgärd** | Det som händer med fristen när attributet läggs på: förlängning, förkortning, frysning … | En rad i mallens åtgärdsmeny |

Katalogerna för aktiviteter och flöden är tomma och **öppna**: andra id godtas och markeras som okända. Det gör att man kan börja använda id:n innan katalogen är klar.

---

## 4. Dina fält och var de finns i tjänsten

Fälten motsvarar kolumnerna på arbetssidan [Förlängning, frysning och förkortning per domän](../../docs/shared/time-limits/tmp-forlangning-frysning-per-doman.md).

### 4.1 Fristen (mallen)

| Fält | I tjänsten | Nyckel i mallen | Kontroll i gränssnittet |
|------|------------|-----------------|-------------------------|
| Processlista start, stopp | Referens, strikt katalog | `references.domain_start`, `domain_end` | Rullista med text |
| Kortnamn | Mallens namn, per språk | `name` | Textfält per språk |
| Beskrivande text | Per språk | `description` | Textområde per språk |
| Villkor / åtgärdsattribut | Åtgärdsmenyn | `actions` | Tabell med en rad per åtgärd (4.2) |
| Aktivitet start, stopp | Referens, öppen katalog | `references.activity_start`, `activity_end` | Sökbar lista. Fri inmatning ger en varning |
| Flöde start, stopp | Referens, öppen katalog | `references.flow_start`, `flow_end` | Som aktivitet |
| Händelse start | Startpunkt | `start` (en eller flera) | Sökbar lista över startpunkter |
| Händelse stopp | Stopphändelse | `stop` (en eller flera) | Sökbar lista över händelser |
| Typ | Per åtgärd, inte per mall (se nedan) | `actions[].type` | Rullista i varje åtgärdsrad |

**Typ hör till åtgärden.** På arbetssidan har varje rad en typ, eftersom varje rad är en åtgärd. I tjänsten beskrivs en frist en gång, med en meny av åtgärder, och varje åtgärd har sin typ. Vilken sorts frist som löper räknas sedan fram: ordinarie, ny frist, förkortad frist eller översyn (`kind`), och egenskapen visar om den är förlängd, förkortad eller fryst.

**Det här saknas i listan men behövs för att räkna:**

| Fält | Varför | Nyckel |
|------|--------|--------|
| Längd och enhet | Grundfristen, till exempel 10 dagar. Tom längd betyder "så snart som möjligt" | `duration` |
| Beräkningsregel | Hur slutet räknas (se 4.3) | `rule` |
| Följd | Vad som händer när fristen passeras | `consequence.category` och `text` |
| Varning före slut | Valfri. Annars gäller tjänstens standard | `warning` |
| Källa | Var fristen står, till exempel "APR art. 35.4" | `source` |

### 4.2 En rad i åtgärdsmenyn

| Fält | I tjänsten | Nyckel | Kommentar |
|------|------------|--------|-----------|
| Namn | Attributet och dess text | `attributes` | Ett eller flera attribut. Flera betyder att alla måste gälla, till exempel förvar och suspensiv verkan |
| Effekt | Förlängning, förkortning, frysning, uppskjutande, förfarandebyte, följd uteblir, ingen påverkan | `type` | |
| ± tid | Hur tiden ändras | `mode` och `duration` | **+** lägger till tid. **Ny** ger en ny total längd. **Samma igen** räknar samma längd från en ny start. **Till händelse** gäller tills en händelse. **Enligt avtal** anges när åtgärden tillämpas |
| Enhet | timmar, dagar, arbetsdagar, veckor, månader, år | `duration` | Se 4.3 |
| Start | Ny startpunkt | `new_start` | Tom betyder oförändrad startpunkt. En ny startpunkt ger en ny frist som ersätter den gamla |
| Stopp | Händelse som avslutar åtgärden | `until` | För "till händelse", uppskjutande och följd som uteblir |
| Maxtak | Längden är ett tak | `cap` | Den som lägger på attributet kan begära en kortare längd. Flera grunder med samma tak delar det |

**Minus finns inte.** Rättsakterna anger nästan alltid en ny längd, till exempel "förkortas till 4 dagar". En förkortning anges därför som en ny total längd. Behövs "−2 dagar" kan ett sådant sätt läggas till.

**Avancerat** (dolt som standard): återgång (förkortad frist som går tillbaka till den ordinarie), utesluter (attribut som inte får kombineras), krav, egen följd, översyn med intervall, målmall vid förfarandebyte, längd anges vid tillämpning.

### 4.3 Enheter och regler

| Enhet | Betyder |
|-------|---------|
| timmar | Förfluten tid i jurisdiktionens tidszon. Flyttas aldrig till en arbetsdag |
| dagar | **Kalenderdagar.** Händelsedagen räknas inte |
| arbetsdagar | Bara arbetsdagar räknas. Helger och helgdagar hoppas över |
| veckor, månader, år | Samma veckodag eller datum. Saknas datumet blir det månadens sista dag |

"Dagar med regler" är dagar plus **beräkningsregeln**, som väljs per mall:

| Regel | Slutar fristen på en helgdag | Minst två arbetsdagar | Aftnar räknas som helgdag |
|-------|------------------------------|:---:|:---:|
| Pakten (`EU_PACT`) | Nästa arbetsdag | Nej | Nej |
| 1182/71 (`EU_1182`) | Nästa arbetsdag | Ja | Nej |
| Svensk lagstadgad tid (`SE_STATUTORY`, eller `NATIONAL`) | Nästa arbetsdag | Nej | Ja |

---

## 5. Översikt och bevakning

| ID | Krav | Nivå | Roll | Tjänsten |
|----|------|------|------|----------|
| UI-01 | Startsidan visar frister i användarens ärenden som går ut inom en vald tid (standard 7 dagar), frister i varning och frister som har passerats men inte är avslutade | Ska | Handläggare | Finns |
| UI-02 | Antal frister per nivå (normal, varning, utgången) visas som siffror som går att klicka på | Bör | Alla | Finns |
| UI-03 | Följder som har inträffat sedan användaren senast loggade in visas, också återkallade följder | Bör | Handläggare | Delvis |

## 6. Fristlista och sök

![Skiss: fristlistan](diagrams/ui-fristlista.svg)

Källa: [`ui-fristlista.pu`](diagrams/ui-fristlista.pu)

| ID | Krav | Nivå | Roll | Tjänsten |
|----|------|------|------|----------|
| UI-10 | Lista med kolumnerna ärende, kortnamn, processlista start → stopp, status, nivå, egenskap, start, slut och återstående tid | Ska | Alla | Finns |
| UI-11 | Fritextsökning på kortnamn, ärende, mall och beskrivande text | Ska | Alla | Finns |
| UI-12 | Filter på status, nivå, egenskap, mall, processlista, aktivitet, flöde, roll och slutdatum | Ska | Alla | Delvis |
| UI-13 | Sortering på varje kolumn och bläddring i sidor | Ska | Alla | Saknas |
| UI-14 | Sparade sökningar per användare | Bör | Alla | Saknas |
| UI-15 | Export av listan till CSV och Excel, med texter och id | Bör | Granskare | Delvis |
| UI-16 | Användaren väljer vilka kolumner som visas | Kan | Alla | — |

## 7. Ärende och frist

| ID | Krav | Nivå | Roll | Tjänsten |
|----|------|------|------|----------|
| UI-20 | Ärendevyn visar alla frister, räknare, händelser, varningar och följder i ärendet | Ska | Handläggare | Finns |
| UI-21 | Fristvyn visar alla fält med text för varje id. Ett id utan text markeras som okänt | Ska | Alla | Finns |
| UI-22 | En tidslinje visar start, varning, mål och slut, och kedjan: vilken frist som ersatts, förkortats eller gäller igen | Ska | Alla | Finns |
| UI-23 | "Varför slutar fristen då?": beräkningens steg visas, till exempel "2027-02-28 är söndag → nästa arbetsdag 2027-03-01" | Ska | Alla | Finns |
| UI-24 | Historik och logg med tid, aktör, källa och slut före och efter | Ska | Alla | Finns |
| UI-25 | Åtgärdsmenyn visar de åtgärder som går att lägga på just nu, med krav och oklarheter ur fristmodellen | Ska | Handläggare | Finns |
| UI-26 | Lägga på ett åtgärdsattribut, med begärd längd när åtgärden har ett tak eller kräver en längd, och med datum när det inträffade | Ska | Handläggare | Finns |
| UI-27 | Effekten av en åtgärd förhandsvisas innan den bekräftas: nytt slut, ny frist, avvisning och orsak | Ska | Handläggare | Saknas |
| UI-28 | Registrera en händelse (stopp, omstart, ny startpunkt) med tid för när den inträffade. En bakdaterad händelse ger en varning och visar vad som ändras | Ska | Handläggare | Delvis |
| UI-29 | En avvisad åtgärd visar tjänstens orsak på användarens språk | Ska | Handläggare | Finns |

## 8. Skapa frist

| ID | Krav | Nivå | Roll | Tjänsten |
|----|------|------|------|----------|
| UI-30 | Skapa från mall: sök mall på kortnamn, processlista eller id, välj startpunkt och starttid eller "vänta på startpunkten", ange egen varningsgräns och referenser | Ska | Handläggare | Finns |
| UI-31 | Skapa on demand: kortnamn, längd och enhet (eller "så snart som möjligt" med internt mål), beräkningsregel, följd, startpunkt, stopphändelse, räknas bakåt | Ska | Handläggare | Finns |
| UI-32 | Provräkna innan sparande: slutdatum, varningstid och beräkningens steg | Ska | Alla | Delvis |
| UI-33 | Ett dubbelklick eller en ny sändning skapar inte två frister | Ska | Alla | Finns |

## 9. Mallar

![Skiss: mallredigeraren](diagrams/ui-mallredigerare.svg)

Källa: [`ui-mallredigerare.pu`](diagrams/ui-mallredigerare.pu)

| ID | Krav | Nivå | Roll | Tjänsten |
|----|------|------|------|----------|
| UI-40 | Mallkatalog: alla mallar med kortnamn, processlista, längd, ursprung (konfiguration eller gränssnitt), version och status | Ska | Alla | Finns |
| UI-41 | Mallredigerare med fälten i avsnitt 4.1, i fyra grupper: identitet (id, kortnamn, beskrivning), koppling (processlista, aktivitet, flöde, händelse start och stopp), längd och beräkning, åtgärdsmeny | Ska | Administratör | Finns |
| UI-42 | Åtgärdsmenyn redigeras som en tabell med en rad per åtgärd och kolumnerna i avsnitt 4.2. Avancerade fält visas på begäran | Ska | Administratör | Finns |
| UI-43 | Formuläret kontrolleras av tjänsten innan utkastet sparas. Fel visas vid fältet. Noteringar, till exempel ett id som saknas i katalogen, visas utan att hindra sparandet | Ska | Administratör | Finns |
| UI-44 | Utkast, publicera och avveckla. En publicerad version ändras aldrig. En ändring blir en ny version | Ska | Administratör | Finns |
| UI-45 | Versionshistorik med vem och när, och jämförelse mellan två versioner | Bör | Administratör | Delvis |
| UI-46 | Provkörning av ett utkast: ett förlopp med händelser och attribut visar slut, varningar och följder, utan att något sparas i ett ärende | Bör | Administratör | Saknas |
| UI-47 | Kopiera en mall, också en mall ur konfigurationen, som utgångspunkt för en ny | Bör | Administratör | Delvis |
| UI-48 | Konfigurationens mallar visas skrivskyddade, med källan i fristmodellen | Ska | Alla | Finns |

## 10. Kataloger, koder och kalender

| ID | Krav | Nivå | Roll | Tjänsten |
|----|------|------|------|----------|
| UI-50 | Visa katalogerna (processlistor, aktiviteter, flöden, roller) och koderna (startpunkter, händelser, attribut) med texter och beskrivningar | Ska | Alla | Finns |
| UI-51 | Lägga till och ändra poster i katalogerna, med text per språk och överordnad post | Bör | Administratör | Saknas |
| UI-52 | Lista id som används i frister men saknas i katalogerna, så att de kan fyllas i | Bör | Administratör | Delvis |
| UI-53 | Beräkningsverktyg: start, längd, enhet och regel ger slut med steg | Bör | Alla | Delvis |
| UI-54 | Helgdagar per jurisdiktion och år | Kan | Alla | Delvis |
| UI-55 | Prenumerera på varningar och följder för egna ärenden, mallar eller referenser | Bör | Handläggare | Delvis |

## 10b. Statistik

Uppföljning och EU-rapportering görs i en annan programvara. Gränssnittet visar bara enkla siffror för den egna verksamheten.

| ID | Krav | Nivå | Roll | Tjänsten |
|----|------|------|------|----------|
| UI-60 | Andel hållna frister och ledtid per mall för en vald period, med jämförelse mot föregående period | Bör | Granskare | Finns |
| UI-61 | Antal löpande, varnade och försenade frister per dag, som diagram | Bör | Granskare | Finns |
| UI-62 | Vilka förlängningsgrunder som används och hur ofta | Kan | Granskare | Finns |
| UI-63 | Siffrorna visar definitionsversion och om de har rättats i efterhand | Bör | Granskare | Finns |

## 11. Generellt

| ID | Krav | Nivå | Roll | Tjänsten |
|----|------|------|------|----------|
| UI-80 | Svenska och engelska. Användaren byter språk utan att ladda om data | Ska | Alla | Finns |
| UI-81 | Tider visas i lokal tid med tidszon. En frist som slutar vid dagens slut visas som ett datum | Ska | Alla | Finns |
| UI-82 | Inloggning med organisationens identitetstjänst (OIDC). Rollen styr vad användaren ser och gör | Ska | Alla | Saknas |
| UI-83 | Användarens id sparas som aktör på varje kommando | Ska | Alla | Finns |
| UI-84 | Tillgänglighet enligt WCAG 2.1 nivå AA | Ska | Alla | — |
| UI-85 | Listan med 10 000 frister visas inom 2 sekunder | Bör | Alla | Saknas |

---

## 12. Stöd i tjänsten

Gränssnittet anropar tjänsten genom HTTP-API:et, som inte är byggt. Varje anrop motsvarar en metod i `Service`:

| Gränssnittet behöver | `Service` | Krav i krav.md |
|----------------------|-----------|----------------|
| Mallar, koder, kataloger, enheter, regler, kategorier och texter | `catalog(client, language)` | UIS-01 |
| Ett ärende med texter för alla id | `get_case(case, client, language)` | UIS-02 |
| Sök i alla ärenden | `find(text=, status=, level=, flags=, template=, references=, due_before=)` | UIS-05 |
| Skapa frist, attribut, händelse | `execute(client, case, command, idempotency_key)` | API-07 |
| Spara utkast, publicera, avveckla | `save_template`, `publish_template`, `retire_template` | UIS-03, UIS-04 |
| Mallar med versioner | `templates(client, language, include_drafts)` | UIS-04 |

Klientsystemet `time-limits-ui` i `config/clients.yaml` har rätt att hantera mallar (`manage_templates`). Användarens roll kontrolleras i gränssnittet tills tjänsten får användarbehörighet.

**Det som saknas i tjänsten:**

| Saknas | Behövs för | Förslag |
|--------|-----------|---------|
| HTTP-API och inloggning | Allt | FastAPI ovanpå `Service`, OIDC för användare och OAuth2 för system |
| Förhandsvisning utan att spara | UI-27, UI-32, UI-46 | Kör kommandot på ett uppspelat ärende och spara inte. Motorn klarar det redan |
| Sortering och sidor i sökningen | UI-13, UI-85 | Index i PostgreSQL (DB-07) |
| Filter på slutdatum efter, och på startdatum | UI-12 | Fler parametrar i `find` |
| Redigering av kataloger | UI-51 | Katalogposter i databasen, som mallarna |
| Lista över okända id | UI-52 | Sammanställning ur ögonblicksbilderna |
| Alla versioner av en mall | UI-45 | `templates` ger senaste versionen. En metod som listar alla versioner behövs. Jämförelsen görs i gränssnittet |
| En mall i samma form som `save_template` tar emot | UI-47 | `catalog` beskriver mallen för visning. Kopiering kräver mallens definition |
| Användarnivå för prenumerationer | UI-55 | Prenumerationer finns per klientsystem |
| Export | UI-15 | Görs i gränssnittet från sökningen |
