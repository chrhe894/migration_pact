# Krav: tidsfristmotor och tidsfristtjänst

Kraven bygger på dokumentationen i kunskapsbasen, främst:

- [Tidsfrister](../../docs/shared/time-limits/README.md), avsnittet Beräkning av tidsfrister
- [Frysning och förlängning](../../docs/shared/time-limits/concepts/frysning-och-forlangning.md)
- [Konsekvens vid överskriden frist](../../docs/shared/time-limits/concepts/konsekvens-vid-overskriden-frist.md)
- [Obestämda tidsangivelser](../../docs/shared/time-limits/concepts/obestamda-tidsangivelser.md)
- [Fristmodell med åtgärdsattribut](../../docs/shared/time-limits/concepts/fristmodell.md) och [`fristmodell.yaml`](../../docs/shared/time-limits/data/fristmodell.yaml)
- [Förvar, beslutskatalog](../../docs/shared/detention/decision-catalogue.md) och [Sammanräkning av förvarstid](../../docs/shared/detention/open_questions/aggregation-of-detention-time.md)

**Ska** är krav som ska uppfyllas. **Bör** är krav för en senare version. Kolumnen *Visas i* pekar på exemplen i [`examples/`](../examples/) som kontrollerar kravet när man kör `python -m time_limits demo`, eller på ett kommando.

**Testfall:** [testfall.md](testfall.md) beskriver testfallen steg för steg och visar vilka testfall som kontrollerar varje krav. Krav som inte kan testas automatiskt har en manuell kontroll där. Kör alla med `python -m time_limits test`.

Allt som skiljer mellan rättsliga ramverk, processer och klientsystem är konfiguration (avsnitt 0), eftersom framtidens ärendehanteringssystem inte är kända. Tjänsten är till för Sverige och använder svenska texter.

---

## 0. Generalitet och konfiguration

| ID | Krav | Nivå | Visas i |
|----|------|------|---------|
| GEN-01 | Motorn innehåller ingen kod för en viss rättsakt. Kalender, beräkningsregler, följdkategorier, mallar, processer, referenstyper, klientsystem och texter är konfiguration. | Ska | `config/` |
| GEN-02 | Konfigurationen har engelska nycklar. Koder (till exempel `S-GODT`, `AVVIK`, `BH-VERKST`) är data och får skrivas på vilket språk som helst. | Ska | `config/` |
| GEN-03 | Sveriges kalender har tidszon, veckoslut och helgdagar och ligger i en konfigurationsfil som kan ändras varje år. Helgdagar anges med regler: fast datum, förskjutning från västlig eller ortodox påsk, veckodag i ett intervall, n:e veckodagen i en månad, eller uttryckliga datum. Varje helgdag har ett slag, till exempel `public` eller `eve`. | Ska | `holidays 2027 --kinds public,eve` |
| GEN-04 | En beräkningsregel anger flytt till arbetsdag (`roll`), minsta antal arbetsdagar, hur timfrister börjar och vilka slag av helgdagar som inte är arbetsdagar. Regler finns i ramverket (till exempel `EU_PACT`, `EU_1182`) eller i kalenderfilen (`SE_STATUTORY`). Regeln `NATIONAL` betyder kalenderns egen regel. | Ska | `calc ... --rule NATIONAL` |
| GEN-05 | En frist har ett eget id som applikationen skapar och som aldrig ändras. Den kan också kopplas till referenser som ärendehanteringssystemet anger: `dossId`, `ärendeId`, process, flöde, aktivitet, roll eller annat. Referenstyperna definieras i konfigurationen, med tillåtna värden eller `any`, så att ett nytt ärendehanteringssystem kan få egna typer utan kodändring. Applikationen kontrollerar och sparar referenserna men tolkar dem inte. Fristens id och referenserna skickas oförändrade i varje utgående meddelande, så att mottagaren kan koppla meddelandet till rätt frist. Klienter kan söka och prenumerera på referenserna. En referenstyp kan ha flera värden på samma frist, till exempel flera `dossId`. | Ska | Delvis: `service-demo`. Ett värde per referenstyp i Python-versionen |
| GEN-07 | Konfigurationen kontrolleras när den läses in: okända nycklar, regler, kategorier, referensvärden, mallar och räknare ger fel. Koder utan beskrivning ger en notering. | Ska | `config` |
| GEN-08 | Konfigurationen har en version: versionsnumret i `settings.yaml` och en kontrollsumma över alla filer. | Ska | `config` |
| GEN-09 | Fristmodellen i dokumentationen är källan för EU-paktens mallar. Ett verktyg bygger ramverksfilen från modellen och en fil med kompletteringar, och kan kontrollera att filen är aktuell. | Ska | `tools/import_fristmodell.py --check` |
| GEN-10 | Varje id som en frist kan kopplas till (processlista, aktivitet, flöde, roll) finns i en katalog med text (`config/catalogs.yaml`). En referenstyp är strikt (id:t måste finnas i katalogen) eller öppen (andra id godtas och markeras som okända). Öppna kataloger gör att id:n kan läggas in efter hand. | Ska | TC-UIS-01, TC-UIS-02 |
| GEN-11 | En mall har ett kortnamn (`name`) och kan ha en beskrivande text (`description`). | Ska | TC-UIS-01 |

## 1. Beräkning av slutpunkt

| ID | Krav | Nivå | Källa | Visas i |
|----|------|------|-------|---------|
| BER-01 | Händelsedagen räknas inte. | Ska | APR 73 a, AMMR 75 a, 2024/1349 art. 11 a, 1182/71 art. 3.1 | Alla |
| BER-02 | En frist i veckor eller månader slutar samma veckodag eller datum. Saknas datumet i sista månaden slutar fristen månadens sista dag. År räknas som tolv månader. | Ska | APR 73 b, AMMR 75 b–c | `calc 2027-01-31 "1 month"` |
| BER-03 | Lördagar, söndagar och helgdagar räknas. Slutar fristen på en sådan dag är nästa arbetsdag sista dag. | Ska | APR 73 c, AMMR 75 d, 1182/71 art. 3.4 | 05, 08, 11 |
| BER-04 | Helgdagar beräknas för varje år, inklusive rörliga helgdagar, för Sverige. Kalendern kan kompletteras med andra dagar. | Ska | 1182/71 art. 2, APR 73 c ("officiella helgdagar i den berörda medlemsstaten") | `holidays 2027` |
| BER-05 | En frist på två dagar eller mer ska omfatta minst två arbetsdagar, när beräkningsregeln säger det. | Ska | 1182/71 art. 3.5 | 06 |
| BER-06 | Arbetsdagar kan användas som enhet. | Ska | APR 23.2 b, AMMR 23.2 b, mottagandedirektivet 27.1 | 12 |
| BER-07 | En timfrist räknas som förfluten tid i svensk tidszon. Enligt 1182/71 börjar den vid nästa hela timme. Den flyttas inte till en arbetsdag. | Ska | 1182/71 art. 3.1, 3.4 | 12 |
| BER-08 | En frist kan räknas bakåt från en händelse. Den flyttas inte till en arbetsdag. | Ska | 1182/71 art. 3.4, AMMR 67.10 | 10 |
| BER-09 | Beräkningsregeln anges per mall. Regler som inte är kontrollerade mot källtext i repot markeras (`verified: false`). | Ska | Sidan Tidsfrister, Rättslig grund för beräkningen | `template F-AMMR-46` |
| BER-10 | Varje beräkning visar stegen, så att resultatet kan förklaras. | Ska | — | `calc` |
| BER-11 | Ett tillägg i en annan enhet räknas från det nominella slutet. Flytt till arbetsdag görs bara en gång, sist. | Ska | APR 73, AMMR 75 | — |

## 2. Frister

| ID | Krav | Nivå | Källa | Visas i |
|----|------|------|-------|---------|
| FR-01 | En frist kan skapas från en mall eller "on demand" med namn, längd, startpunkt, beräkningsregel, följd och stopphändelser. | Ska | — | 10 |
| FR-02 | En frist kan vänta på sin startpunkt och startar när händelsen registreras. Har händelsen redan registrerats startar fristen direkt. | Ska | Startpunkter i fristmodellen | 07 |
| FR-03 | En frist uppfylls av en stopphändelse. Uppfylls den efter slutet markeras den som uppfylld sent. | Ska | — | 08 |
| FR-04 | En frist kan sakna längd ("så snart som möjligt") och ha ett internt mål. Målet är inte en rättslig frist och visas separat. | Ska | Obestämda tidsangivelser | 10 |
| FR-05 | En frist kan startas om av en händelse, till exempel ny prövning av förvar eller översyn vid uppskjutande. | Ska | UtlL 10:16–17, APR 35.7 | 05, 09 |
| FR-06 | En frist kan registreras med en startpunkt bakåt i tiden eller framåt i tiden. | Ska | — | 10 |
| FR-07 | Motorns klocka går bara framåt. Alla frister som passeras behandlas i tidsordning. Bakdaterade händelser flyttar inte klockan (FR-09). | Ska | — | 07, 08 |
| FR-08 | Motorn kan lista frister som går ut inom en viss tid och söka frister på ärende, status, mall och referenser. Se också avsnitt 4b. | Ska | — | `Engine.upcoming`, `Engine.find` |
| FR-09 | En händelse eller ett attribut kan registreras **bakdaterat**, till exempel när Polismyndigheten har gjort screeningen och Migrationsverket får ärendet senare. Fristerna räknas från den tidpunkt då händelsen inträffade. Har en frist redan passerats när startpunkten registreras skapas följden med rätt datum, och det loggas. | Ska | Screening 8.3 (från omhändertagandet), Eurodac 22.2 | 12 |
| FR-10 | Visar en bakdaterad stopphändelse att fristen hölls återkallas följden. Har följden redan skapat en ny händelse varnar motorn, eftersom kedjan inte räknas om automatiskt. | Ska | — | 12 |

## 3. Åtgärder och åtgärdsattribut

| ID | Krav | Nivå | Källa | Visas i |
|----|------|------|-------|---------|
| ÅT-01 | Ett åtgärdsattribut utlöser en åtgärd ur fristens meny. Kräver åtgärden flera attribut (till exempel `FÖRVAR` + `SUSP`) väljs den före en åtgärd med ett av dem. | Ska | Fristmodellen | 03 |
| ÅT-02 | Förlängning och förkortning kan ersätta längden eller lägga till en längd. "Högst" är ett tak (`cap`). En begärd längd får inte överstiga taket. | Ska | APR 35.2, 35.5, AMMR 46.2 | 05, 13 |
| ÅT-03 | Grunder med samma effekt delar tak. Ett tillägg kan göras i steg upp till taket men inte över det. | Ska | APR 35.5 | 05 |
| ÅT-04 | En åtgärd med ny startpunkt skapar en ny frist som ersätter föregångaren. Föregångaren löper tills den nya fristen startar. Går föregångaren ut först avbryts den nya. | Ska | AMMR 46.2, 2025/2055 art. 28.3 | 01, 02 |
| ÅT-05 | Frysning pausar inte fristen. Föregångaren fryses och en ny full frist räknas från den nya startpunkten. | Ska | AMMR 45.3 b, 46.1, 67.11, Kris 12.2 d | 03 |
| ÅT-06 | En förkortning med återgång skapar en förkortad frist. Den ordinarie fristen är skuggad under tiden och gäller igen när den förkortade passeras. | Ska | AMMR 45.4 | 04 |
| ÅT-07 | Uppskjutande spärrar förfarandet eller verkställigheten till en händelse, men fristen löper. Uppskjutandet kan ha en yttersta gräns och en översyn. | Ska | AMMR 43.3, APR 35.7, Kris 12.4 | 03, 05 |
| ÅT-08 | Vid förfarandebyte avslutas fristen och en frist i det nya förfarandet startar. | Ska | APR 21.2, 42.2, 53.2 | 11 |
| ÅT-09 | En följd kan vila till en händelse, trots att fristen har passerats. | Ska | AMMR 39.1 fjärde st. | — |
| ÅT-10 | Ett attribut som uttryckligen inte påverkar fristen avvisas med en förklaring. | Ska | 2025/2055 art. 6.3, 9.2 | — |
| ÅT-11 | Kombinationer som inte är tillåtna avvisas. | Ska | APR 51.2, Kris 11.1 | 11 |
| ÅT-12 | En frist kan gälla till en händelse i stället för en fast tid. | Ska | AMMR 37.3, APR 29.9, Eurodac 29.9 | — |
| ÅT-13 | Ett attribut på en frist som inte har startat sparas och tillämpas när fristen startar. | Ska | — | — |
| ÅT-14 | En längd kan anges vid tillämpningen, när texten inte anger en fast längd. | Ska | AMMR 51.5, 53.1 b | — |
| ÅT-15 | Den som tillämpar en åtgärd ska kunna se vad som krävs (till exempel en underrättelse) och vad texten inte säger. | Ska | Fristmodellen, fälten krav och oklart | `template` |
| ÅT-16 | Görs ansökan hos en myndighet som inte registrerar (till exempel polisen) ska den myndigheten underrätta inom tre arbetsdagar, och registreringsfristen på fem dagar räknas från att den registrerande myndigheten fick informationen. | Ska | APR 27.3 | 12 |

## 4. Händelser och processer

| ID | Krav | Nivå | Källa | Visas i |
|----|------|------|-------|---------|
| HP-01 | En händelse har kod, tid, ärende, data, aktör och källa. | Ska | — | Alla |
| HP-02 | En process lyssnar på händelser och kan starta, starta om och stoppa frister och räknare. Villkor kan ställas på händelsens data. | Ska | Förvar som händelsestyrd process | 08, 09 |
| HP-03 | En följd kan skapa en ny händelse, så att frister kan kedjas. | Ska | AMMR 40.8, 41.4, 67.9, UtlL 10:19 | 07, 08 |
| HP-04 | Ett nytt förvarsbeslut med en annan grund ersätter grundtaket. Samma grund startar inte om taket. | Ska | Beslutskatalogen, K1 | 08 |
| HP-05 | Processer och mallar definieras i YAML utan kodändring. En process kan ha egen beräkningsregel och egna referenser för sina mallar. | Ska | — | `config/processes/detention.yaml` |

## 4b. Bevakning, nivå och egenskap

En frist beskrivs med tre oberoende dimensioner. **Status** är var fristen är i sin livscykel (avsnitt 2). **Bevakningsnivå** är hur nära slutet fristen är just nu. **Egenskap** är hur fristen har ändrats. De hålls isär eftersom en frist kan vara både förlängd och i varning samtidigt.

| ID | Krav | Nivå | Källa | Visas i |
|----|------|------|-------|---------|
| BEV-01 | Motorn varnar när en konfigurerbar tid återstår av fristen, till exempel 7 dagar. Varningen ges en gång och loggas med tid. | Ska | — | 13 |
| BEV-02 | Varningsgränsen väljs i ordningen: fristens egen gräns, mallens gräns, gränsen för fristens enhet, standardgränsen. Gränserna anges i `config/settings.yaml` (`warnings`), per mall (`warning`) eller när fristen skapas. | Ska | — | 13 |
| BEV-03 | Gränsen kan anges i timmar, dagar, arbetsdagar, veckor eller månader. Med arbetsdagar ges varningen vid början av den dag då så många arbetsdagar återstår, slutdagen inräknad. | Ska | — | 13 |
| BEV-04 | Flyttas slutet senare så att varningstiden ännu inte har kommit, kan varningen ges igen. | Ska | — | 13 |
| BEV-05 | Bevakningsnivån är `NORMAL`, `WARNING` eller `EXPIRED` vid en given tidpunkt. Frister som väntar, är frysta eller avslutade har ingen nivå. | Ska | — | 13 |
| BEV-06 | Egenskapen är `NORMAL` eller en eller flera av `EXTENDED`, `SHORTENED` (också påskyndat förfarande), `FROZEN`, `POSTPONED` och `OPEN_ENDED` (gäller till en händelse). En ny frist ärver egenskaperna från den frist den ersätter. | Ska | Fristmodellen, åtgärdstyper | 13 |
| BEV-07 | En mall kan ange en händelse som skapas när varningen ges (`on_warning`), så att en process kan reagera. | Ska | — | — |
| BEV-08 | Varningar skickas vidare till användare (e-post, uppgiftslista). Tjänsten lämnar dem till prenumeranter (DB-05). | Bör | — | — |

## 5. Sammanräkning

| ID | Krav | Nivå | Källa | Visas i |
|----|------|------|-------|---------|
| SR-01 | En räknare summerar tid över flera perioder. Tiden mellan perioderna räknas inte. Räknaren visar när taket nås. | Ska | UtlL 10:13 andra st., 2026/2280 art. 30.4 | 09 |
| SR-02 | En räknare kan börja en ny period och få ett högre tak. | Ska | 2026/2280 art. 30.3 andra st., UtlL 10:13 (synnerliga skäl) | — |

## 6. Följder

| ID | Krav | Nivå | Källa | Visas i |
|----|------|------|-------|---------|
| FÖ-01 | Varje frist har en följdkategori. När fristen passeras skapas en följd med tid, kategori och text. | Ska | Konsekvens vid överskriden frist | Alla |
| FÖ-02 | Vad en kategori innebär är konfiguration. Med `keeps_open` blir fristen försenad (`OVERDUE`) och bevakas vidare. Annars blir den utgången (`EXPIRED`). Nu gäller `keeps_open` för "skyldigheten kvarstår", "ingen följd angiven" och "uttryckligen ingen följd". | Ska | Konsekvens vid överskriden frist | 08, 12 |
| FÖ-03 | En kategori med `hard_limit` (nu "förbud") markeras som hård gräns i följden. | Ska | UtlL 10:11–13 | 09 |
| FÖ-04 | En åtgärd kan ha en egen följd, till exempel frigivning vid förvar. | Ska | AMMR 45.4 | 04 |

## 7. Spårbarhet och export

| ID | Krav | Nivå | Källa | Visas i |
|----|------|------|-------|---------|
| SP-01 | Varje ändring loggas med tid, aktör, källa och slut före och efter. | Ska | Fristmodellen, steg 4 | Alla |
| SP-02 | Tillståndet kan exporteras som JSON. | Ska | — | `Engine.snapshot`, `Engine.save` |
| SP-03 | Tillståndet kan återskapas. Det görs genom att spela upp kommandologgen (DB-01), inte genom att läsa in JSON. | Ska | — | `--service` |

## 8. Katalog

| ID | Krav | Nivå | Källa | Visas i |
|----|------|------|-------|---------|
| KAT-01 | EU-paktens mallar byggs från fristmodellen i dokumentationen och kompletteras med följdkategori, stopphändelser, händelser vid utgång, varningsgräns och beräkningsregel per akt (`overrides.yaml`). | Ska | `fristmodell.yaml`, `config/frameworks/eu-pact/overrides.yaml` | `templates` |
| KAT-02 | Kompletteringarna kontrolleras när ramverksfilen byggs: de måste avse frister och åtgärder som finns, och en åtgärd med egen följd måste ha en följdkategori. | Ska | — | `tools/import_fristmodell.py` |
| KAT-03 | Appen ingår inte i den publicerade sajten. | Ska | `mkdocs.yml` (`docs_dir: docs`) | — |

## 8b. Lagring

| ID | Krav | Nivå | Visas i |
|----|------|------|---------|
| DB-01 | Varje kommando sparas i en kommandologg som bara kan läggas till i. Loggen är sanningen. Ett ärende byggs om genom att kommandona spelas upp i ordning med den aktuella konfigurationen. | Ska | `--service` |
| DB-02 | Ärendet sparas också som en ögonblicksbild med klocka och nästa tidpunkt då något händer (varning, utgång eller tak), så att schemaläggaren bara läser ett index och sökningar inte kräver uppspelning. | Ska | `service-demo` |
| DB-03 | Ett kommando, dess loggrad, ögonblicksbilden och nya meddelanden i outboxen skrivs i samma transaktion. Misslyckas kommandot sparas ingenting. | Ska | — |
| DB-04 | Ärendet sparar konfigurationsversionen det skapades med. Svaret visar om konfigurationen har ändrats sedan dess. | Ska | `service-demo` |
| DB-05 | Varningar, följder och återkallade följder läggs i en outbox och lämnas till prenumeranter minst en gång. Ett meddelande har en unik nyckel, så att mottagaren kan sortera bort dubbletter. Misslyckad leverans försöks igen. | Ska | `service-demo` |
| DB-06 | Lagringen sker nu i SQLite (standardbiblioteket). Gränssnittet är detsamma för en PostgreSQL-lagring. | Ska | `store.py` |
| DB-07 | PostgreSQL-lagring för drift med flera serverinstanser. | Bör | — |
| DB-08 | Ögonblicksbilder att spela upp från, så att långa ärenden inte behöver spelas upp från början. | Bör | — |

## 8c. Stöd för gränssnitt

Kraven gör det möjligt att bygga ett gränssnitt ovanpå tjänsten. Gränssnittet självt beskrivs i [ui-krav.md](ui-krav.md).

| ID | Krav | Nivå | Visas i |
|----|------|------|---------|
| UIS-01 | Tjänsten ger en katalog med allt ett gränssnitt behöver, med texter: mallar med åtgärdsmenyer, startpunkter, händelser och attribut, referenstyper med sina kataloger, enheter, beräkningsregler, följdkategorier och texterna för statusar, nivåer, egenskaper, typer och sätt (`Service.catalog`). Klienten ser bara de mallar den får använda. | Ska | TC-UIS-01 |
| UIS-02 | Ögonblicksbilden av ett ärende har för varje frist texten för varje referens, kod och attribut, och mallens beskrivande text. Ett id utan text har värdet null. | Ska | TC-UIS-01, TC-UIS-02 |
| UIS-03 | En klient med rätten `manage_templates` kan skapa en mall som utkast, publicera den och avveckla den. Utkastet kontrolleras mot konfigurationen innan det sparas. Ett id som konfigurationen redan har kan inte användas. | Ska | TC-UIS-01 |
| UIS-04 | Varje mallversion sparas och ändras aldrig. En frist från en lagrad mall sparar versionen, så att nya versioner inte ändrar frister som redan finns, och uppspelning ger samma resultat. En avvecklad mall kan inte användas för nya frister. | Ska | TC-UIS-01 |
| UIS-05 | Frister kan sökas i alla ärenden på text (namn, mall, ärende, beskrivning), status, nivå, egenskap, mall, referenser och slutdatum. | Ska | TC-UIS-01 |

## 8d. Statistik

Uppföljning och rapportering till EU sköts av en annan programvara. Den frågar tjänsten efter både läget nu och historik. Statistiken räknas en gång per dygn. Definitionerna står i `time_limits/statistics.py` och i [design.md, avsnitt 10.7](design.md).

| ID | Krav | Nivå | Visas i |
|----|------|------|---------|
| STA-01 | Varje ändring i ett ärende ger statistikhändelser som skrivs i samma transaktion som kommandot och aldrig ändras. En händelse har två tider: när det inträffade och när tjänsten fick veta det. Också en frist som passeras och uppfylls inom samma kommando ger båda händelserna. | Ska | TC-STA-01 |
| STA-02 | Direktdata: alla frister just nu, en rad var, med status, nivå vid vald tid, egenskap, mall och version, följdkategori, start, slut och referenser. | Ska | TC-STA-01 |
| STA-03 | Läget nu räknat per dimension: mall, mallversion, status, nivå, typ, följdkategori, egenskap eller referens. | Ska | TC-STA-01, TC-STA-02 |
| STA-04 | Historiken hämtas i id-ordning i omgångar (markören `after_id`), filtrerad på händelsetyp och på tid för när det inträffade eller registrerades. | Ska | TC-STA-01 |
| STA-05 | Nyckeltal för en period, per dimension (också klient, månad och vecka): utfall, andel hållna frister, ledtid (median och 90:e percentil), varningar, förlängningar, avvisade åtgärder, bakdateringar och återkallade följder. Definitionerna har en version. | Ska | TC-STA-01 |
| STA-06 | En rättelse, till exempel en återkallad följd, ger en ny händelse. Nyckeltalen kan tas fram som tjänsten kände till dem vid en tidpunkt (`as_of`), så att en tidigare rapport kan återskapas. | Ska | TC-STA-01 |
| STA-07 | En gång per dygn räknas fristerna per dimension och dag (`daily_rollup`). Klockorna flyttas först, så att nivåer och utgångar är aktuella. En ny körning samma dag ersätter dagens siffror. | Ska | TC-STA-01 |
| STA-08 | Bara klientsystem med rätten `statistics` får läsa statistiken. Varje svar har metadata: definitionsversion, konfigurationsversion, pseudonymisering, gräns för små antal och om statistiken behöver byggas om. | Ska | TC-STA-01 |
| STA-09 | Statistiken innehåller inga ärende-id. De ersätts med en pseudonym (HMAC-SHA256 med ett hemligt salt från en miljövariabel). Samma ärende får alltid samma pseudonym. | Ska | TC-STA-02 |
| STA-10 | Grupper med färre fall än en inställd gräns (`min_count`) döljs i sammanställningarna. | Ska | TC-STA-02 |
| STA-11 | Statistikhändelserna kan byggas om från kommandologgen och blir då identiska. Behövs efter en ändring av definitioner eller konfiguration. | Ska | Varje körning i tjänsteläget |
| STA-12 | Export till ett datalager, och index i PostgreSQL för stora mängder. | Bör | — |

## 9. Tjänst och API
> Arkitekturen är ändrad till händelser via Eventströmmar. Se [avsnitt 9b](#9b-integration-med-eventstrommar-ny-arkitektur). Kraven nedan gäller tills de nya är prövade.


Motorn körs som en tjänst som flera system anropar. Tjänstelagret (`service.py`) är byggt. HTTP-API:et är nästa steg. Design: [design.md, avsnitt 10](design.md).

| ID | Krav | Nivå | Status |
|----|------|------|--------|
| API-01 | Tjänsten har ett REST-API med JSON över HTTPS, beskrivet i OpenAPI. Alla funktioner i motorn som krävs ovan går att nå via API:et. | Ska | Inte byggt |
| API-02 | Klientsystem autentiseras (OAuth2 klientuppgifter eller mTLS). | Ska | Inte byggt |
| API-03 | Behörigheten styr vilka mallar, händelsekoder, attribut och ärenden ett klientsystem får använda (`config/clients.yaml`). | Ska | Byggt |
| API-04 | Tider anges med tidszon. Tjänsten lagrar i UTC och räknar i svensk tidszon. | Ska | Delvis: tjänstelagret tar emot lokal tid |
| API-05 | Tjänsten äger klockan. En schemaläggare ger varningar och skapar följder utan att någon klient anropar (`Service.tick`). | Ska | Byggt, schemaläggaren saknas |
| API-06 | Kommandon för samma ärende behandlas ett i taget. | Ska | Byggt (skrivlås i SQLite) |
| API-07 | Varje skrivande anrop kan ha en dubblettnyckel, så att en klient kan försöka igen utan att något sker två gånger. Samma nyckel med en annan begäran avvisas. | Ska | Byggt |
| API-08 | Alla kommandon sparas i en oföränderlig logg med klient, tid för registrering och tid då det inträffade. Ärendets tillstånd kan byggas om från loggen. | Ska | Byggt |
| API-09 | När en bakdaterad händelse kommer räknas ärendet om i den ordning sakerna inträffade, så att kedjor av följder blir rätt (löser ÖF-13). | Bör | Inte byggt: uppspelning sker i registreringsordning |
| API-10 | System kan prenumerera på varningar, följder och återkallade följder, filtrerat på ärende och referenser. Notiser skickas minst en gång, med id och signatur, och med nya försök vid fel. | Ska | Delvis: signatur saknas |
| API-11 | Ändringar i konfigurationen ska inte ändra frister som redan löper, om inte en migrering görs. | Ska | Delvis: mallar som skapas i tjänsten är versionerade (UIS-04). För mallar i konfigurationsfilerna sparas versionen och ändring visas (DB-04), men ärendet spelas upp med aktuell konfiguration |
| API-12 | Avvisade åtgärder ger felkod 409 med orsaken från motorn. | Ska | Inte byggt (motorn ger orsaken) |
| API-13 | Ett ärende kan ha externa id från flera system. | Bör | Byggt i tjänstelagret |
| API-14 | Tjänsten sparar inga personuppgifter utöver det processerna kräver. Gallring av loggen beslutas. | Ska | Gallring inte beslutad |

## 9b. Integration med Eventströmmar (ny arkitektur)
Arkitekturen är ändrad: handläggningsstöd skickar händelser till Eventströmmar, och Tidsfrist-service prenumererar på dem. Skiss: [arkitektur.pu](diagrams/arkitektur.pu). Avsnitt 9 beskriver det tidigare upplägget med REST-anrop från varje klient. Kraven i avsnitt 9 ligger kvar tills de nya är prövade. Tabellen längst ned visar vilket krav som ersätts av vilket.
Detaljerna i händelseformatet är inte beslutade. Krav som hänger på dem har status *Öppen*.
| ID | Krav | Nivå | Status |
|----|------|------|--------|
| INT-01 | Tidsfrist-service tar emot händelser genom en prenumeration på Kafka Eventströmmar. Ett handläggningsstöd som skapar en händelse behöver inte känna till tidsfristtjänsten. | Ska | Inte byggt |
| INT-02 | Händelsen har ett eget format som specas separat. Det innehåller minst: ett unikt händelse-id, händelsetyp, avsändande system, tid då det inträffade, `dossId` och/eller `ärendeId`, avsändarens egen nyckel för fristen (när en frist skapas) och egenskaper för tidsfristen. | Ska | Öppen: formatet är inte specat |
| INT-03 | Handläggningsstödet anger vad som har hänt. Tidsfrist-service tolkar händelsen till det motorn ska göra (skapa frist, registrera händelse, lägga på åtgärdsattribut, skapa tillfällig frist). Tolkningen konfigureras per händelsetyp. | Ska | Förslag, inte beslutat |
| INT-04 | Samma händelse kan levereras mer än en gång utan att något sker två gånger. Händelse-id är dubblettnyckel. Samma id med ett annat innehåll avvisas och registreras som fel. | Ska | Inte byggt (motsvarande finns för kommandon) |
| INT-05 | Händelser för samma dossier eller ärende behandlas ett i taget. Ordningen vid leverans antas inte vara den ordning sakerna inträffade. Kafka garanterar ordning bara inom en partition. Eftersom ärenden och personer hör ihop på flera sätt (INT-06) finns det ingen enskild nyckel som ger ordning för båda. Beräkningen följer tiden då det inträffade, och ärendet räknas om när en äldre händelse kommer. | Ska | Inte byggt. Skärper API-09 från Bör till Ska |
| INT-06 | `dossId` är en person (`individId`). Ett ärende kan omfatta flera `dossId`, till exempel en familj, och ett `dossId` kan ha flera ärenden igång samtidigt. En frist kan därför höra till ett eller flera `dossId`, ett `ärendeId` eller båda. Frister kan sökas på vardera: en sökning på ett `dossId` ger personens frister i alla ärenden, och en sökning på ett `ärendeId` ger fristerna för alla personer i ärendet. | Ska | Inte byggt. Ersätter delvis API-13 |
| INT-07 | En händelse som inte kan behandlas (okänd typ, saknade fält, okänt ärende, avvisad åtgärd, annat innehåll med samma id) stoppar inte övriga händelser. Den sparas med orsak, visas som upptäckt fel och kan läggas i ett eget ämne för felhantering. | Ska | Inte byggt. Ersätter API-12 |
| INT-08 | Varningar, följder och återkallade följder skickas till de handläggningsstöd som berörs. Utskick sker minst en gång, med id, och försöker igen vid fel. Vilka system som får vilka meddelanden ställs in i konfigurationen. | Ska | Delvis: outbox och prenumerationer finns. Ersätter API-10 |
| INT-09 | Behörigheten styr vilka avsändande system som får skicka vilka händelsetyper, och vilka som får ta emot vilka meddelanden. | Ska | Delvis: `clients.yaml` finns. Behåller API-03 |
| INT-10 | System som skriver direkt i databasen (SYG, Screening yttre gräns) skriver i samma transaktionsregler som en händelse. Skrivningen ger samma loggpost och samma kontroll. Startdatum för viljeyttring krävs. | Ska | Öppen: vem som äger kontrollen är inte avgjort |
| INT-11 | Handläggare kan se frister per ärende, per dossier och inne i en handläggningsprocess. Det kräver synkrona läsfrågor i tillägg till strömmarna. | Ska | Inte byggt. Ersätter API-01 för läsning |
| INT-12 | Flera ärendehanteringssystem, till exempel gammalt och nytt, kan användas samtidigt mot samma tidsfristapplikation och samma tabeller. Varje system anges som avsändare i händelsen. Systemens egna id och nycklar lagras som referenser (GEN-05), så att inget system behöver känna till ett annat. Utgående meddelanden går till det system som skapade fristen, eller till de system som konfigurationen anger. Behörigheten (INT-09) avgör vilka frister ett system får läsa och ändra. | Ska | Öppen: id-koppling mellan systemen är inte beslutad |
| INT-17 | Samma frist kan ha referenser från flera ärendehanteringssystem. När ett ärende flyttas från det gamla till det nya systemet behålls fristen och dess id, och det nya systemets referenser läggs till. Samma avsändare och samma egna nyckel ger alltid samma frist (skapande med dubblettskydd, INT-04). | Ska | Inte byggt |
| INT-18 | En frist kan startas från olika lägen och stoppas från olika processer och delprocesser i ärendesystemet. Händelsen pekar ut fristen med frist-id eller med referenser. Startpunkter och stopphändelser per mall är konfiguration. Ett stopp av en frist som redan är avslutad ger ingen felaktig ändring och registreras som en notering. | Ska | Delvis: start- och stopphändelser finns i mallarna. Uppslag på referenser saknas |
| INT-19 | Samma frist kan visas och ge larm i flera vyer. Larm och uppdateringar skickas till varje vy eller process som prenumererar via referenser. Meddelandet har frist-id och ett larm-id, så att samma larm kan kännas igen när det visas på flera ställen. | Ska | Delvis: prenumeration på referenser finns. Larm-id saknas |
| INT-20 | Ett frist-id gäller så länge fristen finns i något ärendesystem. När en frist ersätts (ny frist, förfarandebyte) skickas både det gamla och det nya id:t. Ett gammalt id kan slås upp till den frist som gäller nu. | Ska | Delvis: motorn kopplar ersatt och ersättande frist. Uppslag på gammalt id saknas |
| INT-21 | Varje mall har en ägare som anges i konfigurationen. Ägaren får skapa fristen, ändra den (stoppa, förlänga, frysa, flytta) och ta bort den. Andra system kan läsa fristen och ta emot meddelanden om den. Andra system kan få rätt till enskilda åtgärder, till exempel att registrera en stopphändelse, genom en uttrycklig inställning. En ägare är normalt ett system. Under en övergång kan ägarskapet anges för flera avsändande system, till exempel det gamla och det nya ärendesystemet (INT-12). Behörigheten i INT-09 gäller även här. | Ska | Delvis: behörighet per klient finns (`clients.yaml`). Ägare per mall saknas |
| INT-22 | När en frist ändras, till exempel stoppas, förlängs, fryses eller ersätts, skickas ändringen till alla som har fristen: ägaren och de system och vyer som prenumererar via referenser (till exempel Förvar och Mottagning). Meddelandet har frist-id, ny status, vilken åtgärd som orsakade ändringen och vem som utförde den. En ändring som en handläggare gör i en vy syns därmed i de andra. | Ska | Delvis: utskick av följder och varningar finns. Meddelande vid varje ändring saknas |
| INT-23 | Ett larm upphör när fristen stoppas eller ändras så att larmet inte längre gäller. Det kräver ingen kvittering. Kvittering, att en handläggare har sett larmet, kan läggas till. | Kan | Öppen: behovet av kvittering är inte avgjort |
| INT-13 | Tidsfrist-applikationen visar när krisberedskap är initierad och när trycket är högt. | Bör | Öppen: definition och utlösare saknas |
| INT-14 | Tidsfrist-applikationen har en översikt och hälsostatus (läget nu, fel, eftersläpning). Statistikkraven i avsnitt 8d gäller. | Ska | Delvis: statistik finns |
| INT-15 | Tidsfrist-service kan anropa en processmotor (Camunda). | Kan | Öppen: ej beslutat |
| INT-16 | Tjänsten äger klockan (API-05). En schemaläggare ger varningar och skapar följder utan att någon skickar en händelse. | Ska | Behåller API-05 |

### Vilka krav i avsnitt 9 som påverkas
| Krav i avsnitt 9 | Läge | Nytt krav |
|------------------|------|-----------|
| API-01 REST-API | Gäller bara läsning | INT-01, INT-11 |
| API-02 Autentisering | Flyttas till strömnivån | INT-09 |
| API-03 Behörighet | Oförändrat | INT-09 |
| API-04 Tidszon | Oförändrat | — |
| API-05 Klockan | Oförändrat | INT-16 |
| API-06 Ett i taget | Omformulerat | INT-05 |
| API-07 Dubblettskydd | Omformulerat | INT-04 |
| API-08 Oföränderlig logg | Oförändrat | — |
| API-09 Bakdaterade händelser | Skärps | INT-05 |
| API-10 Prenumerationer | Omformulerat | INT-08 |
| API-11 Konfigurationsändringar | Oförändrat | — |
| API-12 Avvisade åtgärder | Omformulerat | INT-07 |
| API-13 Externa id | Omformulerat | INT-06, INT-12, INT-17, INT-18, INT-19, INT-20, INT-21, INT-22, GEN-05 |
| API-14 Personuppgifter | Oförändrat | — |

## 10. Avgränsning

Det som saknas nu:

- HTTP-API, autentisering och schemaläggare (avsnitt 9)
- PostgreSQL-lagring och ögonblicksbilder att spela upp från (DB-07, DB-08)
- användargränssnitt och integration med ärendesystem

---

## 11. Öppna frågor

Frågorna kommer från dokumentationen eller uppstod när motorn byggdes. Motorn har ett standardval för varje fråga. Valet kan ändras i konfigurationen där det anges.

| ID | Fråga | Standardval i motorn | Ändras i |
|----|-------|----------------------|----------|
| ÖF-01 | Gäller 1182/71 art. 3.5 (minst två arbetsdagar) för APR och AMMR, som har egna beräkningsregler utan den regeln? | Nej (`EU_PACT`) | `rule_by_act` i `overrides.yaml` |
| ÖF-02 | Hur ska timfrister (Eurodac 72 h) hanteras över helger? | Förfluten tid, ingen flytt | `rules.py` |
| ÖF-03 | Ingår midsommarafton, julafton och nyårsafton i Sveriges officiella helgdagar enligt 1182/71? Listan finns inte i repot. | Nej för EU-reglerna, ja för svensk lagstadgad tid | `holiday_kinds` per regel |
| ÖF-04 | Räknas den nya fristen vid förfarandebyte från inlämnandet eller från bytet? | Den nya fristens egen startpunkt (inlämnandet) om den är registrerad | `target_template` i `overrides.yaml` |
| ÖF-05 | Kan förlängningen till ett år (frihetsberövad) kombineras med förlängningen till tre år (AMMR 46.2)? | Tillåts | `excludes` |
| ÖF-06 | Gäller tremånadersregeln i AMMR 46.2 andra st. även när en förlängd frist närmar sig slutet? | Ja, attributet kan läggas på | — |
| ÖF-07 | Hur räknas ett tak i månader över flera perioder? Räknas tid med olika grunder samman för vuxna? | Virtuell sammanhängande tidslinje. Grundtaket per grund | `accumulator.py`, `config/processes/detention.yaml` |
| ÖF-08 | Gäller tyst bekräftelse (AMMR 41.4) efter den förlängda fristen vid kris (Kris 12.2 c)? | Ja, samma följd | `overrides.yaml` |
| ÖF-09 | Räknas tystnad som godtagande redan efter en kortare brådskande svarsfrist (AMMR 40.7)? | Ja | `overrides.yaml` |
| ÖF-10 | Lagen (1930:173) om beräkning av lagstadgad tid finns inte i repot. Frister i utlänningslagen räknas med en regel som inte är kontrollerad mot källtext. | `SE_STATUTORY`, `verified: false` | `config/jurisdictions/se.yaml` |
| ÖF-11 | Överklagandefristen har svensk längd (UtlL 14:1 a). Räknas den med APR 73 eller med svensk regel? | APR 73 (`EU_PACT`) | `rule` i `overrides.yaml` |
| ÖF-12 | Sommartid: timfrister räknas som förfluten tid bara om tidszonsdata finns (paketet `tzdata` på Windows). Annars används väggklocka. | Väggklocka om `tzdata` saknas | Installation |
| ÖF-13 | En bakdaterad händelse räknar inte om följder som redan har skapat nya händelser (till exempel tyst godkännande som startat en överföringsfrist). Ska kedjan räknas om automatiskt? | Nej, varning i loggen. Tjänsten kan lösa det genom uppspelning i den ordning sakerna inträffade (API-09) | `engine._retract` |
| ÖF-14 | APR 27.3 säger inte vad som gäller om underrättelsen kommer efter tre arbetsdagar. | Registreringsfristen räknas ändå från att informationen kom | `fristmodell.yaml` |
| ÖF-15 | Vilka varningsgränser ska gälla? Standardvalen är förslag: 7 dagar, 24 timmar för timfrister, 2 arbetsdagar för frister i dagar och arbetsdagar, 1 månad för prövning i sak. | Förslagen | `config/settings.yaml`, `overrides.yaml` |
| ÖF-16 | Ska ett ärende spelas upp med den konfiguration det skapades med, eller med den aktuella? Det första kräver att gamla konfigurationsversioner sparas. | Aktuell konfiguration. Versionen sparas och ändring visas | `service.py` |
| ÖF-17 | Ansvarskompensation får bara gälla ansökningar där fristen i AMMR 39.1 inte har löpt ut (63.8 c). Motorn kan inte låta en frist bero på en annan frists status. Ska det byggas in, till exempel som ett villkor på mallen? | Nej. Klienten kontrollerar villkoret. Det står i startnoten för `F-AMMR-69-2` och `F-AMMR-63-5` | `overrides.yaml` |
| ÖF-18 | Vad skiljer processlista, processteg, aktivitet, flöde, händelse och åtgärd? Begreppen avgör vilka kataloger som behövs. | Arbetsdefinitioner i [ui-krav.md](ui-krav.md), avsnitt 3. Katalogerna för aktivitet och flöde är tomma och öppna | `config/catalogs.yaml`, `config/reference_types.yaml` |
