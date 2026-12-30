# Testfall: tidsfristmotor och tidsfristtjänst

Genererad av `tools/gen_testfall.py` från [`tests/`](../tests/), [`examples/`](../examples/) och [`tests/coverage.yaml`](../tests/coverage.yaml). Ändra inte filen för hand. Kraven finns i [krav.md](krav.md).

## Köra testfallen

```bash
python -m time_limits test --quiet           # alla testfall och exempel, i sina lägen
python -m time_limits test --only 'TC-BER-*'  # ett urval
python -m time_limits run tests/tc_ber_02_helgdagar_regler.yaml            # ett testfall, direkt
python -m time_limits run --service tests/tc_db_01_tick_outbox.yaml        # ett testfall, genom tjänsten
python tools/gen_testfall.py --check         # dokumentet är aktuellt och alla krav har täckning
```

Ett testfall körs i ett eller två **lägen**:

- **direkt:** kommandona tillämpas på motorn i minnet.
- **tjänst:** varje steg är ett kommando till `Service` med SQLite i minnet. Kontrollerna görs på ärendet som byggs om från kommandologgen. I slutet kontrolleras att det ombyggda ärendet är identiskt med samma kommandon körda i minnet, och att outboxen har ett meddelande per varning, följd och återkallad följd.

Tider utan klockslag betyder kl. 12:00. Ett tidssteg flyttar klockan och behandlar varningar och utgångar fram till tiden. I tjänsteläget sparas det som ett `advance`-kommando. Ett tidssteg med `tick` anropar i stället schemaläggarens `tick`, som bara flyttar klockan om något är på tur.

Antal: 33 testfall och exempel, 125 Ska-krav, 7 Bör-krav.

---

## Spårbarhet: krav och testfall

| Krav | Nivå | Krav i korthet | Testfall | Övrig täckning |
|------|------|----------------|----------|----------------|
| GEN-01 | Ska | Motorn innehåller ingen kod för en viss rättsakt. Kalender, beräkningsregler, följdkatego… | — | granskning |
| GEN-02 | Ska | Konfigurationen har engelska nycklar. Koder (till exempel S-GODT, AVVIK, BH-VERKST) är da… | — | granskning |
| GEN-03 | Ska | Sveriges kalender har tidszon, veckoslut och helgdagar och ligger i en konfigurationsfil… | [TC-BER-02](#tc-ber-02-beräkning-helgdagar-aftnar-per-beräkningsregel-regeln-national-och-extra-helgdag), [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| GEN-04 | Ska | En beräkningsregel anger flytt till arbetsdag (roll), minsta antal arbetsdagar, hur timfr… | [TC-BER-02](#tc-ber-02-beräkning-helgdagar-aftnar-per-beräkningsregel-regeln-national-och-extra-helgdag) |  |
| GEN-05 | Ska | En frist har ett eget id som applikationen skapar och som aldrig ändras. Den kan också ko… | [TC-GEN-01](#tc-gen-01-referenser-och-språk) |  |
| GEN-07 | Ska | Konfigurationen kontrolleras när den läses in: okända nycklar, regler, kategorier, refere… | [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| GEN-08 | Ska | Konfigurationen har en version: versionsnumret i settings.yaml och en kontrollsumma över… | [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| GEN-09 | Ska | Fristmodellen i dokumentationen är källan för EU-paktens mallar. Ett verktyg bygger ramve… | [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| GEN-10 | Ska | Varje id som en frist kan kopplas till (processlista, aktivitet, flöde, roll) finns i en… | [TC-UIS-01](#tc-uis-01-mall-från-gränssnittet-utkast-publicering-versioner-och-texter), [TC-UIS-02](#tc-uis-02-texter-för-idn-i-konfigurationens-mallar-och-id-som-saknas-i-katalogen) |  |
| GEN-11 | Ska | En mall har ett kortnamn (name) och kan ha en beskrivande text (description). | [TC-UIS-01](#tc-uis-01-mall-från-gränssnittet-utkast-publicering-versioner-och-texter) |  |
| BER-01 | Ska | Händelsedagen räknas inte. | [TC-BER-01](#tc-ber-01-beräkning-månadens-sista-dag-år-veckor-och-flytt-till-arbetsdag) | varje körning |
| BER-02 | Ska | En frist i veckor eller månader slutar samma veckodag eller datum. Saknas datumet i sista… | [TC-BER-01](#tc-ber-01-beräkning-månadens-sista-dag-år-veckor-och-flytt-till-arbetsdag) |  |
| BER-03 | Ska | Lördagar, söndagar och helgdagar räknas. Slutar fristen på en sådan dag är nästa arbetsda… | [TC-BER-01](#tc-ber-01-beräkning-månadens-sista-dag-år-veckor-och-flytt-till-arbetsdag), [TC-BER-02](#tc-ber-02-beräkning-helgdagar-aftnar-per-beräkningsregel-regeln-national-och-extra-helgdag), [EX-05](#ex-05-apr-354357-förlängning-gemensamt-tak-och-uppskjutande), [EX-06](#ex-06-screening-118271-art-35-och-förkortning-efter-72-timmar), [EX-08](#ex-08-förvar-sökande-domstolsfrist-och-utebliven-ny-prövning), [EX-11](#ex-11-apr-512-förlängningar-som-inte-får-kombineras-och-förfarandebyte-vid-sårbarhet) |  |
| BER-04 | Ska | Helgdagar beräknas för varje år, inklusive rörliga helgdagar, för Sverige. Kalendern kan… | [TC-BER-02](#tc-ber-02-beräkning-helgdagar-aftnar-per-beräkningsregel-regeln-national-och-extra-helgdag) |  |
| BER-05 | Ska | En frist på två dagar eller mer ska omfatta minst två arbetsdagar, när beräkningsregeln s… | [TC-BER-03](#tc-ber-03-beräkning-timfrister-arbetsdagar-och-minst-två-arbetsdagar-118271), [EX-06](#ex-06-screening-118271-art-35-och-förkortning-efter-72-timmar) |  |
| BER-06 | Ska | Arbetsdagar kan användas som enhet. | [TC-BER-03](#tc-ber-03-beräkning-timfrister-arbetsdagar-och-minst-två-arbetsdagar-118271), [EX-12](#ex-12-polisens-screening-bakdaterade-startpunkter-och-ansökan-hos-polisen) |  |
| BER-07 | Ska | En timfrist räknas som förfluten tid i svensk tidszon. Enligt 1182/71 börjar den vid näst… | [TC-BER-03](#tc-ber-03-beräkning-timfrister-arbetsdagar-och-minst-två-arbetsdagar-118271), [EX-12](#ex-12-polisens-screening-bakdaterade-startpunkter-och-ansökan-hos-polisen) |  |
| BER-08 | Ska | En frist kan räknas bakåt från en händelse. Den flyttas inte till en arbetsdag. | [EX-10](#ex-10-frister-on-demand-obestämd-frist-med-mål-och-bakåträknad-varseltid) |  |
| BER-09 | Ska | Beräkningsregeln anges per mall. Regler som inte är kontrollerade mot källtext i repot ma… | [TC-BER-02](#tc-ber-02-beräkning-helgdagar-aftnar-per-beräkningsregel-regeln-national-och-extra-helgdag), [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| BER-10 | Ska | Varje beräkning visar stegen, så att resultatet kan förklaras. | [TC-BER-01](#tc-ber-01-beräkning-månadens-sista-dag-år-veckor-och-flytt-till-arbetsdag), [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| BER-11 | Ska | Ett tillägg i en annan enhet räknas från det nominella slutet. Flytt till arbetsdag görs… | [TC-BER-04](#tc-ber-04-tillägg-i-annan-enhet-längd-som-måste-anges-och-längd-enligt-avtal) |  |
| FR-01 | Ska | En frist kan skapas från en mall eller "on demand" med namn, längd, startpunkt, beräkning… | [EX-10](#ex-10-frister-on-demand-obestämd-frist-med-mål-och-bakåträknad-varseltid) |  |
| FR-02 | Ska | En frist kan vänta på sin startpunkt och startar när händelsen registreras. Har händelsen… | [TC-FR-01](#tc-fr-01-startpunkt-som-redan-inträffat-försenad-frist-och-sökning), [EX-07](#ex-07-ammr-408-tyst-godkännande-startar-beslut-och-överföring) |  |
| FR-03 | Ska | En frist uppfylls av en stopphändelse. Uppfylls den efter slutet markeras den som uppfyll… | [TC-FR-01](#tc-fr-01-startpunkt-som-redan-inträffat-försenad-frist-och-sökning), [EX-08](#ex-08-förvar-sökande-domstolsfrist-och-utebliven-ny-prövning) |  |
| FR-04 | Ska | En frist kan sakna längd ("så snart som möjligt") och ha ett internt mål. Målet är inte e… | [EX-10](#ex-10-frister-on-demand-obestämd-frist-med-mål-och-bakåträknad-varseltid) |  |
| FR-05 | Ska | En frist kan startas om av en händelse, till exempel ny prövning av förvar eller översyn… | [EX-05](#ex-05-apr-354357-förlängning-gemensamt-tak-och-uppskjutande), [EX-09](#ex-09-förvar-barn-i-säkerhetsärende-sammanlagd-tid-över-två-perioder) |  |
| FR-06 | Ska | En frist kan registreras med en startpunkt bakåt i tiden eller framåt i tiden. | [EX-10](#ex-10-frister-on-demand-obestämd-frist-med-mål-och-bakåträknad-varseltid) |  |
| FR-07 | Ska | Motorns klocka går bara framåt. Alla frister som passeras behandlas i tidsordning. Bakdat… | [EX-07](#ex-07-ammr-408-tyst-godkännande-startar-beslut-och-överföring), [EX-08](#ex-08-förvar-sökande-domstolsfrist-och-utebliven-ny-prövning) |  |
| FR-08 | Ska | Motorn kan lista frister som går ut inom en viss tid och söka frister på ärende, status,… | [TC-FR-01](#tc-fr-01-startpunkt-som-redan-inträffat-försenad-frist-och-sökning), [TC-GEN-01](#tc-gen-01-referenser-och-språk) |  |
| FR-09 | Ska | En händelse eller ett attribut kan registreras bakdaterat, till exempel när Polismyndighe… | [TC-DB-02](#tc-db-02-tjänsten-bakdaterad-frist-följd-och-återkallad-följd-i-outboxen), [EX-12](#ex-12-polisens-screening-bakdaterade-startpunkter-och-ansökan-hos-polisen) |  |
| FR-10 | Ska | Visar en bakdaterad stopphändelse att fristen hölls återkallas följden. Har följden redan… | [TC-DB-02](#tc-db-02-tjänsten-bakdaterad-frist-följd-och-återkallad-följd-i-outboxen), [EX-12](#ex-12-polisens-screening-bakdaterade-startpunkter-och-ansökan-hos-polisen) |  |
| ÅT-01 | Ska | Ett åtgärdsattribut utlöser en åtgärd ur fristens meny. Kräver åtgärden flera attribut (t… | [EX-03](#ex-03-ammr-433-och-461-begärd-och-beviljad-suspensiv-verkan) |  |
| ÅT-02 | Ska | Förlängning och förkortning kan ersätta längden eller lägga till en längd. "Högst" är ett… | [TC-ÅT-01](#tc-åt-01-attribut-på-en-frist-som-inte-har-startat-begärd-längd-och-tak), [EX-05](#ex-05-apr-354357-förlängning-gemensamt-tak-och-uppskjutande), [EX-13](#ex-13-bevakning-varning-när-en-viss-tid-återstår-nivå-och-egenskap) |  |
| ÅT-03 | Ska | Grunder med samma effekt delar tak. Ett tillägg kan göras i steg upp till taket men inte… | [EX-05](#ex-05-apr-354357-förlängning-gemensamt-tak-och-uppskjutande) |  |
| ÅT-04 | Ska | En åtgärd med ny startpunkt skapar en ny frist som ersätter föregångaren. Föregångaren lö… | [EX-01](#ex-01-ammr-462-överföring-när-personen-avviker), [EX-02](#ex-02-ammr-462-underrättelsen-kommer-för-sent) |  |
| ÅT-05 | Ska | Frysning pausar inte fristen. Föregångaren fryses och en ny full frist räknas från den ny… | [EX-03](#ex-03-ammr-433-och-461-begärd-och-beviljad-suspensiv-verkan) |  |
| ÅT-06 | Ska | En förkortning med återgång skapar en förkortad frist. Den ordinarie fristen är skuggad u… | [EX-04](#ex-04-ammr-453-och-454-förvar-frigivning-och-återgång) |  |
| ÅT-07 | Ska | Uppskjutande spärrar förfarandet eller verkställigheten till en händelse, men fristen löp… | [EX-03](#ex-03-ammr-433-och-461-begärd-och-beviljad-suspensiv-verkan), [EX-05](#ex-05-apr-354357-förlängning-gemensamt-tak-och-uppskjutande) |  |
| ÅT-08 | Ska | Vid förfarandebyte avslutas fristen och en frist i det nya förfarandet startar. | [EX-11](#ex-11-apr-512-förlängningar-som-inte-får-kombineras-och-förfarandebyte-vid-sårbarhet) |  |
| ÅT-09 | Ska | En följd kan vila till en händelse, trots att fristen har passerats. | [TC-ÅT-02](#tc-åt-02-attribut-utan-påverkan-och-följd-som-vilar-till-en-händelse) |  |
| ÅT-10 | Ska | Ett attribut som uttryckligen inte påverkar fristen avvisas med en förklaring. | [TC-ÅT-02](#tc-åt-02-attribut-utan-påverkan-och-följd-som-vilar-till-en-händelse) |  |
| ÅT-11 | Ska | Kombinationer som inte är tillåtna avvisas. | [EX-11](#ex-11-apr-512-förlängningar-som-inte-får-kombineras-och-förfarandebyte-vid-sårbarhet) |  |
| ÅT-12 | Ska | En frist kan gälla till en händelse i stället för en fast tid. | [TC-ÅT-03](#tc-åt-03-frist-som-gäller-till-en-händelse) |  |
| ÅT-13 | Ska | Ett attribut på en frist som inte har startat sparas och tillämpas när fristen startar. | [TC-ÅT-01](#tc-åt-01-attribut-på-en-frist-som-inte-har-startat-begärd-längd-och-tak) |  |
| ÅT-14 | Ska | En längd kan anges vid tillämpningen, när texten inte anger en fast längd. | [TC-BER-04](#tc-ber-04-tillägg-i-annan-enhet-längd-som-måste-anges-och-längd-enligt-avtal) |  |
| ÅT-15 | Ska | Den som tillämpar en åtgärd ska kunna se vad som krävs (till exempel en underrättelse) oc… | [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| ÅT-16 | Ska | Görs ansökan hos en myndighet som inte registrerar (till exempel polisen) ska den myndigh… | [EX-12](#ex-12-polisens-screening-bakdaterade-startpunkter-och-ansökan-hos-polisen) |  |
| HP-01 | Ska | En händelse har kod, tid, ärende, data, aktör och källa. | [EX-01](#ex-01-ammr-462-överföring-när-personen-avviker) | varje körning |
| HP-02 | Ska | En process lyssnar på händelser och kan starta, starta om och stoppa frister och räknare.… | [TC-HP-01](#tc-hp-01-förvar-samma-grund-startar-inte-om-grundtaket-ny-grund-ersätter-det), [EX-08](#ex-08-förvar-sökande-domstolsfrist-och-utebliven-ny-prövning), [EX-09](#ex-09-förvar-barn-i-säkerhetsärende-sammanlagd-tid-över-två-perioder) |  |
| HP-03 | Ska | En följd kan skapa en ny händelse, så att frister kan kedjas. | [EX-07](#ex-07-ammr-408-tyst-godkännande-startar-beslut-och-överföring), [EX-08](#ex-08-förvar-sökande-domstolsfrist-och-utebliven-ny-prövning) |  |
| HP-04 | Ska | Ett nytt förvarsbeslut med en annan grund ersätter grundtaket. Samma grund startar inte o… | [TC-HP-01](#tc-hp-01-förvar-samma-grund-startar-inte-om-grundtaket-ny-grund-ersätter-det), [EX-08](#ex-08-förvar-sökande-domstolsfrist-och-utebliven-ny-prövning) |  |
| HP-05 | Ska | Processer och mallar definieras i YAML utan kodändring. En process kan ha egen beräknings… | [TC-HP-01](#tc-hp-01-förvar-samma-grund-startar-inte-om-grundtaket-ny-grund-ersätter-det) |  |
| BEV-01 | Ska | Motorn varnar när en konfigurerbar tid återstår av fristen, till exempel 7 dagar. Varning… | [TC-BEV-01](#tc-bev-01-bevakning-egen-varningsgräns-och-händelse-vid-varning), [EX-13](#ex-13-bevakning-varning-när-en-viss-tid-återstår-nivå-och-egenskap) |  |
| BEV-02 | Ska | Varningsgränsen väljs i ordningen: fristens egen gräns, mallens gräns, gränsen för friste… | [TC-BEV-01](#tc-bev-01-bevakning-egen-varningsgräns-och-händelse-vid-varning), [EX-13](#ex-13-bevakning-varning-när-en-viss-tid-återstår-nivå-och-egenskap) |  |
| BEV-03 | Ska | Gränsen kan anges i timmar, dagar, arbetsdagar, veckor eller månader. Med arbetsdagar ges… | [EX-13](#ex-13-bevakning-varning-när-en-viss-tid-återstår-nivå-och-egenskap) |  |
| BEV-04 | Ska | Flyttas slutet senare så att varningstiden ännu inte har kommit, kan varningen ges igen. | [EX-13](#ex-13-bevakning-varning-när-en-viss-tid-återstår-nivå-och-egenskap) |  |
| BEV-05 | Ska | Bevakningsnivån är NORMAL, WARNING eller EXPIRED vid en given tidpunkt. Frister som vänta… | [EX-13](#ex-13-bevakning-varning-när-en-viss-tid-återstår-nivå-och-egenskap) |  |
| BEV-06 | Ska | Egenskapen är NORMAL eller en eller flera av EXTENDED, SHORTENED (också påskyndat förfara… | [EX-13](#ex-13-bevakning-varning-när-en-viss-tid-återstår-nivå-och-egenskap) |  |
| BEV-07 | Ska | En mall kan ange en händelse som skapas när varningen ges (on_warning), så att en process… | [TC-BEV-01](#tc-bev-01-bevakning-egen-varningsgräns-och-händelse-vid-varning) |  |
| BEV-08 | Bör | Varningar skickas vidare till användare (e-post, uppgiftslista). Tjänsten lämnar dem till… | — | inte byggt |
| SR-01 | Ska | En räknare summerar tid över flera perioder. Tiden mellan perioderna räknas inte. Räknare… | [TC-SR-01](#tc-sr-01-räknare-högre-tak-vid-synnerliga-skäl), [EX-09](#ex-09-förvar-barn-i-säkerhetsärende-sammanlagd-tid-över-två-perioder) |  |
| SR-02 | Ska | En räknare kan börja en ny period och få ett högre tak. | [TC-SR-01](#tc-sr-01-räknare-högre-tak-vid-synnerliga-skäl) |  |
| FÖ-01 | Ska | Varje frist har en följdkategori. När fristen passeras skapas en följd med tid, kategori… | [TC-ÅT-02](#tc-åt-02-attribut-utan-påverkan-och-följd-som-vilar-till-en-händelse), [EX-01](#ex-01-ammr-462-överföring-när-personen-avviker), [EX-02](#ex-02-ammr-462-underrättelsen-kommer-för-sent) | varje körning |
| FÖ-02 | Ska | Vad en kategori innebär är konfiguration. Med keeps_open blir fristen försenad (OVERDUE)… | [TC-FR-01](#tc-fr-01-startpunkt-som-redan-inträffat-försenad-frist-och-sökning), [EX-08](#ex-08-förvar-sökande-domstolsfrist-och-utebliven-ny-prövning), [EX-12](#ex-12-polisens-screening-bakdaterade-startpunkter-och-ansökan-hos-polisen) |  |
| FÖ-03 | Ska | En kategori med hard_limit (nu "förbud") markeras som hård gräns i följden. | [EX-09](#ex-09-förvar-barn-i-säkerhetsärende-sammanlagd-tid-över-två-perioder) |  |
| FÖ-04 | Ska | En åtgärd kan ha en egen följd, till exempel frigivning vid förvar. | [EX-04](#ex-04-ammr-453-och-454-förvar-frigivning-och-återgång) |  |
| SP-01 | Ska | Varje ändring loggas med tid, aktör, källa och slut före och efter. | [EX-01](#ex-01-ammr-462-överföring-när-personen-avviker) | varje körning |
| SP-02 | Ska | Tillståndet kan exporteras som JSON. | — | granskning |
| SP-03 | Ska | Tillståndet kan återskapas. Det görs genom att spela upp kommandologgen (DB-01), inte gen… | — | varje körning i tjänsteläget |
| KAT-01 | Ska | EU-paktens mallar byggs från fristmodellen i dokumentationen och kompletteras med följdka… | [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| KAT-02 | Ska | Kompletteringarna kontrolleras när ramverksfilen byggs: de måste avse frister och åtgärde… | [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| KAT-03 | Ska | Appen ingår inte i den publicerade sajten. | — | utanför appen |
| DB-01 | Ska | Varje kommando sparas i en kommandologg som bara kan läggas till i. Loggen är sanningen.… | [TC-API-01](#tc-api-01-tjänsten-behörighet-dubblettskydd-och-kommandon-som-misslyckas) | varje körning i tjänsteläget |
| DB-02 | Ska | Ärendet sparas också som en ögonblicksbild med klocka och nästa tidpunkt då något händer… | [TC-DB-01](#tc-db-01-tjänsten-nästa-tidpunkt-schemaläggning-tick-och-outbox) |  |
| DB-03 | Ska | Ett kommando, dess loggrad, ögonblicksbilden och nya meddelanden i outboxen skrivs i samm… | [TC-API-01](#tc-api-01-tjänsten-behörighet-dubblettskydd-och-kommandon-som-misslyckas) |  |
| DB-04 | Ska | Ärendet sparar konfigurationsversionen det skapades med. Svaret visar om konfigurationen… | [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| DB-05 | Ska | Varningar, följder och återkallade följder läggs i en outbox och lämnas till prenumerante… | [TC-DB-01](#tc-db-01-tjänsten-nästa-tidpunkt-schemaläggning-tick-och-outbox), [TC-DB-02](#tc-db-02-tjänsten-bakdaterad-frist-följd-och-återkallad-följd-i-outboxen) | varje körning i tjänsteläget |
| DB-06 | Ska | Lagringen sker nu i SQLite (standardbiblioteket). Gränssnittet är detsamma för en Postgre… | — | varje körning i tjänsteläget |
| DB-07 | Bör | PostgreSQL-lagring för drift med flera serverinstanser. | — | inte byggt |
| DB-08 | Bör | Ögonblicksbilder att spela upp från, så att långa ärenden inte behöver spelas upp från bö… | — | inte byggt |
| UIS-01 | Ska | Tjänsten ger en katalog med allt ett gränssnitt behöver, med texter: mallar med åtgärdsme… | [TC-UIS-01](#tc-uis-01-mall-från-gränssnittet-utkast-publicering-versioner-och-texter) |  |
| UIS-02 | Ska | Ögonblicksbilden av ett ärende har för varje frist texten för varje referens, kod och att… | [TC-UIS-01](#tc-uis-01-mall-från-gränssnittet-utkast-publicering-versioner-och-texter), [TC-UIS-02](#tc-uis-02-texter-för-idn-i-konfigurationens-mallar-och-id-som-saknas-i-katalogen) |  |
| UIS-03 | Ska | En klient med rätten manage_templates kan skapa en mall som utkast, publicera den och avv… | [TC-UIS-01](#tc-uis-01-mall-från-gränssnittet-utkast-publicering-versioner-och-texter) |  |
| UIS-04 | Ska | Varje mallversion sparas och ändras aldrig. En frist från en lagrad mall sparar versionen… | [TC-UIS-01](#tc-uis-01-mall-från-gränssnittet-utkast-publicering-versioner-och-texter) |  |
| UIS-05 | Ska | Frister kan sökas i alla ärenden på text (namn, mall, ärende, beskrivning), status, nivå,… | [TC-UIS-01](#tc-uis-01-mall-från-gränssnittet-utkast-publicering-versioner-och-texter) |  |
| STA-01 | Ska | Varje ändring i ett ärende ger statistikhändelser som skrivs i samma transaktion som komm… | [TC-STA-01](#tc-sta-01-statistik-direktdata-historik-nyckeltal-dygnsräkning-och-rättelse-i-efterhand) |  |
| STA-02 | Ska | Direktdata: alla frister just nu, en rad var, med status, nivå vid vald tid, egenskap, ma… | [TC-STA-01](#tc-sta-01-statistik-direktdata-historik-nyckeltal-dygnsräkning-och-rättelse-i-efterhand) |  |
| STA-03 | Ska | Läget nu räknat per dimension: mall, mallversion, status, nivå, typ, följdkategori, egens… | [TC-STA-01](#tc-sta-01-statistik-direktdata-historik-nyckeltal-dygnsräkning-och-rättelse-i-efterhand) |  |
| STA-04 | Ska | Historiken hämtas i id-ordning i omgångar (markören after_id), filtrerad på händelsetyp o… | [TC-STA-01](#tc-sta-01-statistik-direktdata-historik-nyckeltal-dygnsräkning-och-rättelse-i-efterhand) |  |
| STA-05 | Ska | Nyckeltal för en period, per dimension (också klient, månad och vecka): utfall, andel hål… | [TC-STA-01](#tc-sta-01-statistik-direktdata-historik-nyckeltal-dygnsräkning-och-rättelse-i-efterhand) |  |
| STA-06 | Ska | En rättelse, till exempel en återkallad följd, ger en ny händelse. Nyckeltalen kan tas fr… | [TC-STA-01](#tc-sta-01-statistik-direktdata-historik-nyckeltal-dygnsräkning-och-rättelse-i-efterhand) |  |
| STA-07 | Ska | En gång per dygn räknas fristerna per dimension och dag (daily_rollup). Klockorna flyttas… | [TC-STA-01](#tc-sta-01-statistik-direktdata-historik-nyckeltal-dygnsräkning-och-rättelse-i-efterhand) |  |
| STA-08 | Ska | Bara klientsystem med rätten statistics får läsa statistiken. Varje svar har metadata: de… | [TC-STA-01](#tc-sta-01-statistik-direktdata-historik-nyckeltal-dygnsräkning-och-rättelse-i-efterhand) |  |
| STA-09 | Ska | Statistiken innehåller inga ärende-id. De ersätts med en pseudonym (HMAC-SHA256 med ett h… | [TC-STA-02](#tc-sta-02-statistik-pseudonymer-och-dolda-små-antal) |  |
| STA-10 | Ska | Grupper med färre fall än en inställd gräns (min_count) döljs i sammanställningarna. | [TC-STA-02](#tc-sta-02-statistik-pseudonymer-och-dolda-små-antal) |  |
| STA-11 | Ska | Statistikhändelserna kan byggas om från kommandologgen och blir då identiska. Behövs efte… | — | varje körning i tjänsteläget |
| STA-12 | Bör | Export till ett datalager, och index i PostgreSQL för stora mängder. | — | inte byggt |
| API-01 | Ska | Tjänsten har ett REST-API med JSON över HTTPS, beskrivet i OpenAPI. Alla funktioner i mot… | — | inte byggt |
| API-02 | Ska | Klientsystem autentiseras (OAuth2 klientuppgifter eller mTLS). | — | inte byggt |
| API-03 | Ska | Behörigheten styr vilka mallar, händelsekoder, attribut och ärenden ett klientsystem får… | [TC-API-01](#tc-api-01-tjänsten-behörighet-dubblettskydd-och-kommandon-som-misslyckas) |  |
| API-04 | Ska | Tider anges med tidszon. Tjänsten lagrar i UTC och räknar i svensk tidszon. | — | inte byggt |
| API-05 | Ska | Tjänsten äger klockan. En schemaläggare ger varningar och skapar följder utan att någon k… | [TC-DB-01](#tc-db-01-tjänsten-nästa-tidpunkt-schemaläggning-tick-och-outbox) |  |
| API-06 | Ska | Kommandon för samma ärende behandlas ett i taget. | — | granskning |
| API-07 | Ska | Varje skrivande anrop kan ha en dubblettnyckel, så att en klient kan försöka igen utan at… | [TC-API-01](#tc-api-01-tjänsten-behörighet-dubblettskydd-och-kommandon-som-misslyckas) |  |
| API-08 | Ska | Alla kommandon sparas i en oföränderlig logg med klient, tid för registrering och tid då… | [TC-API-01](#tc-api-01-tjänsten-behörighet-dubblettskydd-och-kommandon-som-misslyckas) | varje körning i tjänsteläget |
| API-09 | Bör | När en bakdaterad händelse kommer räknas ärendet om i den ordning sakerna inträffade, så… | — | inte byggt |
| API-10 | Ska | System kan prenumerera på varningar, följder och återkallade följder, filtrerat på ärende… | [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) | inte byggt |
| API-11 | Ska | Ändringar i konfigurationen ska inte ändra frister som redan löper, om inte en migrering… | — | inte byggt |
| API-12 | Ska | Avvisade åtgärder ger felkod 409 med orsaken från motorn. | — | inte byggt |
| API-13 | Bör | Ett ärende kan ha externa id från flera system. | [TC-CLI-01](#tc-cli-01-konfiguration-ramverksfilen-och-kommandoraden) |  |
| API-14 | Ska | Tjänsten sparar inga personuppgifter utöver det processerna kräver. Gallring av loggen be… | — | utanför appen |
| INT-01 | Ska | Tidsfrist-service tar emot händelser genom en prenumeration på Kafka Eventströmmar. Ett h… | — | inte byggt |
| INT-02 | Ska | Händelsen har ett eget format som specas separat. Det innehåller minst: ett unikt händels… | — | inte byggt |
| INT-03 | Ska | Handläggningsstödet anger vad som har hänt. Tidsfrist-service tolkar händelsen till det m… | — | inte byggt |
| INT-04 | Ska | Samma händelse kan levereras mer än en gång utan att något sker två gånger. Händelse-id ä… | — | inte byggt |
| INT-05 | Ska | Händelser för samma dossier eller ärende behandlas ett i taget. Ordningen vid leverans an… | — | inte byggt |
| INT-06 | Ska | dossId är en person (individId). Ett ärende kan omfatta flera dossId, till exempel en fam… | — | inte byggt |
| INT-07 | Ska | En händelse som inte kan behandlas (okänd typ, saknade fält, okänt ärende, avvisad åtgärd… | — | inte byggt |
| INT-08 | Ska | Varningar, följder och återkallade följder skickas till de handläggningsstöd som berörs.… | — | inte byggt |
| INT-09 | Ska | Behörigheten styr vilka avsändande system som får skicka vilka händelsetyper, och vilka s… | — | inte byggt |
| INT-10 | Ska | System som skriver direkt i databasen (SYG, Screening yttre gräns) skriver i samma transa… | — | inte byggt |
| INT-11 | Ska | Handläggare kan se frister per ärende, per dossier och inne i en handläggningsprocess. De… | — | inte byggt |
| INT-12 | Ska | Flera ärendehanteringssystem, till exempel gammalt och nytt, kan användas samtidigt mot s… | — | inte byggt |
| INT-17 | Ska | Samma frist kan ha referenser från flera ärendehanteringssystem. När ett ärende flyttas f… | — | inte byggt |
| INT-18 | Ska | En frist kan startas från olika lägen och stoppas från olika processer och delprocesser i… | — | inte byggt |
| INT-19 | Ska | Samma frist kan visas och ge larm i flera vyer. Larm och uppdateringar skickas till varje… | — | inte byggt |
| INT-20 | Ska | Ett frist-id gäller så länge fristen finns i något ärendesystem. När en frist ersätts (ny… | — | inte byggt |
| INT-21 | Ska | Varje mall har en ägare som anges i konfigurationen. Ägaren får skapa fristen, ändra den… | — | inte byggt |
| INT-22 | Ska | När en frist ändras, till exempel stoppas, förlängs, fryses eller ersätts, skickas ändrin… | — | inte byggt |
| INT-13 | Bör | Tidsfrist-applikationen visar när krisberedskap är initierad och när trycket är högt. | — | inte byggt |
| INT-14 | Ska | Tidsfrist-applikationen har en översikt och hälsostatus (läget nu, fel, eftersläpning). S… | — | inte byggt |
| INT-16 | Ska | Tjänsten äger klockan (API-05). En schemaläggare ger varningar och skapar följder utan at… | — | granskning |

**Varje körning:** BER-01: Every expected end assumes that the event day is not counted. HP-01: Every event is recorded with code, time, case, data, actor and source. FÖ-01: Every time limit that passes creates an outcome with time, category and text. SP-01: Every change is logged with time, actor and source. The runner prints the log.

**Varje körning i tjänsteläget:** DB-01: The case rebuilt from the command log must equal the same commands applied in memory. SP-03: As DB-01. The state is recreated by replay, not by reading JSON. API-08: As DB-01. Every command is stored in the log with client and times. DB-05: The number of outbox messages must equal the warnings, outcomes and retractions. DB-06: Every service run uses SqliteStore in memory. STA-11: The statistics events rebuilt from the command log must equal the events written command by command.

---

## Krav utan automatiskt testfall

| Krav | Nivå | Typ | Kontroll |
|------|------|-----|----------|
| GEN-01 | Ska | Granskning | Read time_limits/*.py. No country, legal act, code (for example S-GODT, AVVIK) or calculation rule may appear in the logic. Command: grep -n -E "AMMR\|APR\|EU_PACT\|SE_\|\"(S\|E\|H\|BH\|F)-[A-ZÅÄÖ]" time_limits/*.py. Hits are allowed only in docstrings, comments and the walk-through in cli.py (_service_demo), which runs against the shipped configuration. |
| GEN-02 | Ska | Granskning | Read config/*.yaml and config/*/*.yaml (except labels). All keys are English. Unknown keys in templates, actions, processes and adhoc commands give errors at load (TC-CLI-01 shows the validation). |
| SP-02 | Ska | Granskning | Add save: state.json to an example and run it. The file is JSON with deadlines, counters, events, warnings, outcomes and log, and the texts are in the language of the scenario. |
| KAT-03 | Ska | Utanför appen | In the repository root: python -m mkdocs build, then find site -path '*time_limits_app*' \| wc -l gives 0. |
| API-01 | Ska | Inte byggt | Planned: call every resource in the OpenAPI description. |
| API-02 | Ska | Inte byggt | Planned: a call without valid client credentials gives 401. |
| API-04 | Ska | Inte byggt | Planned: a time with a time zone (2027-03-06T09:00+01:00) and the same time in UTC give the same end. Now the service layer takes local time. |
| API-06 | Ska | Granskning | Two processes send commands to the same case at the same time against one SQLite file. Both succeed, the commands get consecutive seq numbers and the case equals a replay of the log. Not automated: needs parallel processes. |
| API-09 | Bör | Inte byggt | Planned: a backdated event before an expiry with on_expiry changes the chain (ÖF-13). |
| API-10 | Ska | Inte byggt | Signed webhooks are not built. Delivery at least once and retries are shown by service-demo (TC-CLI-01). Planned: a sender that fails once gives attempts 1 and last_error, and the message is sent on the next dispatch. |
| API-11 | Ska | Inte byggt | Planned: change a template, replay a case created before the change (ÖF-16). |
| API-12 | Ska | Inte byggt | Planned: an attribute that is rejected gives HTTP 409 with message code and parameters. |
| API-14 | Ska | Utanför appen | Decision on retention is pending. Check that event data holds only what the processes need. |
| INT-01 | Ska | Inte byggt | Planned: publish an event on the stream. The service receives it and creates the deadline. |
| INT-02 | Ska | Inte byggt | Planned: the event format is not specified. Check every event against the format when it is. |
| INT-03 | Ska | Inte byggt | Planned: each event type in the mapping table gives the expected engine command. A change in the table changes the result without a change in the sender. |
| INT-04 | Ska | Inte byggt | Planned: deliver the same event twice. The second gives the stored result. The same id with other content is recorded as an error. |
| INT-05 | Ska | Inte byggt | Planned: deliver two events for one case in the wrong order. The result equals delivery in the order they occurred (ÖF-13). |
| INT-06 | Ska | Inte byggt | Planned: a family case with three dossId, and a person with two cases. A search on one dossId gives its deadlines in both cases. A search on the case gives the deadlines for all three persons. |
| INT-07 | Ska | Inte byggt | Planned: an event with an unknown type, a missing field or an unknown case is recorded as an error. The next event is still processed. |
| INT-08 | Ska | Inte byggt | Planned: a warning, an outcome and a retraction reach the configured systems at least once, and are retried after a failure. |
| INT-09 | Ska | Inte byggt | Planned: a sender that is not allowed to send an event type is rejected and the attempt is recorded. |
| INT-10 | Ska | Inte byggt | Planned: a direct write from SYG gives the same log entry and the same checks as an event. A write without start date is rejected. |
| INT-11 | Ska | Inte byggt | Planned: read deadlines per case, per dossier and per process. |
| INT-12 | Ska | Inte byggt | Planned: events from the old and the new case system for one case give one set of deadlines. |
| INT-13 | Bör | Inte byggt | Planned: define when crisis readiness is initiated and when pressure is high, then check the overview. |
| INT-14 | Ska | Inte byggt | Planned: the overview shows the present state, errors and backlog. |
| INT-17 | Ska | Inte byggt | Planned: create a deadline from system A, add the references of system B, and send a message. It carries the deadline id and both sets of references. A repeated create with the same sender and key gives the same deadline. |
| INT-18 | Ska | Inte byggt | Planned: start a deadline from two different start events and stop it from two different processes, addressed by id and by references. A stop of a finished deadline changes nothing and is noted. |
| INT-19 | Ska | Inte byggt | Planned: subscribe two views to the same deadline through different references. Both get the alarm, with the same alarm id. |
| INT-20 | Ska | Inte byggt | Planned: replace a deadline by a successor. The message carries both ids. A lookup of the old id gives the current deadline. |
| INT-21 | Ska | Inte byggt | Planned: the owner creates, changes and deletes a deadline. Another system reads it and is rejected when it tries to change it, unless the configuration grants that action. |
| INT-22 | Ska | Inte byggt | Planned: stop a deadline from one view. The owner and every subscribing system receive a message with the new status, the action and the actor. |
| INT-16 | Ska | Granskning | As API-05. Check that the scheduler produces warnings and outcomes without an incoming event. |
| BEV-08 | Bör | Inte byggt | Planned: a warning reaches a user's task list through a subscription. |
| DB-07 | Bör | Inte byggt | Planned: run every test case in service mode against PostgreSQL. |
| STA-12 | Bör | Inte byggt | Planned: export the events to a data warehouse, and run the statistics test cases against PostgreSQL. |
| DB-08 | Bör | Inte byggt | Planned: replay from a snapshot gives the same state as replay from the start. |

---

## Testfall

### TC-API-01 Tjänsten: behörighet, dubblettskydd och kommandon som misslyckas

**Täcker:** API-03, API-07, API-08, DB-01, DB-03. **Läge:** tjänst. **Fil:** [`tests/tc_api_01_behorighet_idempotens.yaml`](../tests/tc_api_01_behorighet_idempotens.yaml). **Ärende:** `T-API-1`.

Klientsystemen får bara använda de mallar, händelser och attribut som clients.yaml tillåter. Samma dubblettnyckel med samma begäran ger det sparade svaret. Samma nyckel med en annan begäran avvisas. Ett kommando som misslyckas sparas inte i kommandologgen.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:00 | Skapa frist `F-AMMR-46` med startpunkt `S-GODT`, som klient `mv-case-system`, dubblettnyckel `mv-1`, (Tidssteget sparas som ett advance-kommando (nr 1)) | Svaret har seq=2 |
| 2 |  | — | Ärendet: kommandon i loggen 2 |
| 3 |  | Skapa frist `F-AMMR-46` med startpunkt `S-GODT`, som klient `mv-case-system`, dubblettnyckel `mv-1` | Svaret har replayed=True, seq=2 |
| 4 |  | — | Ärendet: kommandon i loggen 2 |
| 5 |  | Registrera händelsen `E-ÖVERFÖRD`, som klient `mv-case-system`, dubblettnyckel `mv-1` | Fel `Conflict` med "mv-1". Inget sparas |
| 6 |  | Skapa frist `F-AMMR-46`, som klient `police` | Fel `NotAllowed` med "template F-AMMR-46". Inget sparas |
| 7 |  | Lägg på attribut `AVVIK` på `F-AMMR-46`, som klient `courts` | Fel `NotAllowed` med "attribute AVVIK". Inget sparas |
| 8 |  | Registrera händelsen `S-OMHÄND`, som klient `unknown-system` | Fel `NotAllowed` med "unknown client". Inget sparas |
| 9 |  | Skapa frist on demand `?` "Polisens egen frist": 1 days, som klient `police` | Fel `NotAllowed` med "adhoc". Inget sparas |
| 10 |  | Skapa frist `F-FINNS-INTE`, som klient `mv-case-system` | Fel `InvalidRequest` med "unknown template". Inget sparas |
| 11 |  | — | Ärendet: kommandon i loggen 2 |
| 12 |  | Registrera händelsen `S-OMHÄND`, som klient `police` |  |
| 13 |  | — | Ärendet: kommandon i loggen 3 |

### TC-BER-01 Beräkning: månadens sista dag, år, veckor och flytt till arbetsdag

**Täcker:** BER-01, BER-02, BER-03, BER-10. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_ber_01_manad_ar_vecka.yaml`](../tests/tc_ber_01_manad_ar_vecka.yaml). **Ärende:** `T-BER-1`.

En månad från 31 januari slutar 28 februari, som 2027 är en söndag, och flyttas till måndag 1 mars. Ett år från skottdagen slutar 28 februari året efter. Två veckor slutar samma veckodag. Beräkningen förklaras i steg.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-01-31 10:00 | Skapa frist on demand `T-MANAD` "En månad från 31 januari": 1 months, regel EU_PACT |  |
| 2 |  | — | `T-MANAD`: slut 2027-03-01, stegen innehåller "händelsedag 2027-01-31 räknas inte", stegen innehåller "+1 månad → 2027-02-28", stegen innehåller "2027-02-28 är söndag" |
| 3 |  | Skapa frist on demand `T-AR` "Ett år från skottdagen": 1 years, start 2028-02-29 10:00 |  |
| 4 |  | — | `T-AR`: slut 2029-02-28 |
| 5 |  | Skapa frist on demand `T-VECKOR` "Två veckor från en måndag": 2 weeks, start 2027-03-01 10:00 |  |
| 6 |  | — | `T-VECKOR`: slut 2027-03-15, stegen innehåller "(måndag)" |

### TC-BER-02 Beräkning: helgdagar, aftnar per beräkningsregel, regeln NATIONAL och extra helgdag

**Täcker:** BER-03, BER-04, BER-09, GEN-03, GEN-04. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_ber_02_helgdagar_regler.yaml`](../tests/tc_ber_02_helgdagar_regler.yaml). **Ärende:** `T-BER-2`.

Långfredagen och annandag påsk räknas fram för året. Julafton är en afton (slaget eve). Den räknas inte som helgdag enligt EU-reglerna men är det i svensk lagstadgad tid, som regeln NATIONAL pekar på i Sverige. En extra helgdag i kalendern flyttar slutet.

**Förutsättningar:** extra helgdagar 2027-06-07 (Extra helgdag (test)).

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-24 10:00 | Skapa frist on demand `T-PASK` "Två dagar före påsk": 2 days, regel EU_PACT |  |
| 2 |  | — | `T-PASK`: slut 2027-03-30, stegen innehåller "2027-03-26 är Långfredagen", stegen innehåller "nästa arbetsdag 2027-03-30" |
| 3 |  | Skapa frist on demand `T-JUL-EU` "Tre dagar till julafton enligt EU": 3 days, start 2027-12-21 10:00, regel EU_PACT |  |
| 4 |  | — | `T-JUL-EU`: slut 2027-12-24 |
| 5 |  | Skapa frist on demand `T-JUL-SE` "Tre dagar till julafton enligt nationell regel": 3 days, start 2027-12-21 10:00, regel NATIONAL |  |
| 6 |  | — | `T-JUL-SE`: slut 2027-12-27, stegen innehåller "2027-12-24 är Julafton" |
| 7 |  | Skapa frist on demand `T-EXTRA` "En vecka till en extra helgdag": 1 weeks, start 2027-05-31 10:00, regel EU_PACT |  |
| 8 |  | — | `T-EXTRA`: slut 2027-06-08, stegen innehåller "Extra helgdag (test)" |

### TC-BER-03 Beräkning: timfrister, arbetsdagar och minst två arbetsdagar (1182/71)

**Täcker:** BER-05, BER-06, BER-07. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_ber_03_timmar_arbetsdagar.yaml`](../tests/tc_ber_03_timmar_arbetsdagar.yaml). **Ärende:** `T-BER-3`.

Enligt 1182/71 börjar en timfrist vid nästa hela timme och flyttas inte till en arbetsdag. En frist i arbetsdagar hoppar över helgen och första maj. Screening inom territoriet på tre dagar från en fredag måste omfatta två arbetsdagar och slutar därför tisdag.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:30 | Skapa frist `F-EUR-22` med startpunkt `S-OMHÄND` |  |
| 2 |  | — | `F-EUR-22`: slut 2027-03-04 10:00, stegen innehåller "nästa hela timme 2027-03-01 10:00", stegen innehåller "ingen flytt till arbetsdag för timfrister" |
| 3 | 2027-03-04 09:00 | Skapa frist `F-EUR-23` med startpunkt `S-OLAGL` |  |
| 4 |  | — | `F-EUR-23`: slut 2027-03-07 10:00 |
| 5 | 2027-04-29 10:00 | Skapa frist `F-APR-27-3` |  |
| 6 |  | — | `F-APR-27-3`: slut 2027-05-04, stegen innehåller "3 arbetsdagar → 2027-05-04" |
| 7 | 2027-04-30 10:00 | Skapa frist `F-SCR-8-4` med startpunkt `S-OMHÄNDT` |  |
| 8 |  | — | `F-SCR-8-4`: slut 2027-05-04, stegen innehåller "minst 2 arbetsdagar" |

### TC-BER-04 Tillägg i annan enhet, längd som måste anges och längd enligt avtal

**Täcker:** BER-11, ÅT-14. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_ber_04_tillagg_annan_enhet.yaml`](../tests/tc_ber_04_tillagg_annan_enhet.yaml). **Ärende:** `T-BER-4`.

Fristen för framställan (2 månader) slutar nominellt lördag 13 mars och flyttas till måndag. Undanhållna uppgifter (AMMR 51.5) förlänger fristen lika länge som svaret försenats. Längden måste anges. Tillägget på 10 dagar räknas från det nominella slutet, inte från måndagen. En bilateral överenskommelse (AMMR 53.1 b) ger den längd som står i avtalet.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-01-13 10:00 | Skapa frist `F-AMMR-39` med startpunkt `S-REG` |  |
| 2 |  | — | `F-AMMR-39`: slut 2027-03-15 |
| 3 |  | Lägg på attribut `UNDANH` på `F-AMMR-39` | Åtgärden avvisas<br>Loggen innehåller "längden måste anges" |
| 4 |  | Lägg på attribut `UNDANH` på `F-AMMR-39`, begärd längd 10 days | Åtgärden avvisas inte |
| 5 |  | — | `F-AMMR-39`: slut 2027-03-23, längd 2 months, egenskap EXTENDED, stegen innehåller "tillägg 10 dagar från 2027-03-13" |
| 6 | 2027-01-14 10:00 | Skapa frist `F-AMMR-40` med startpunkt `S-MOTTFR` |  |
| 7 |  | — | `F-AMMR-40`: slut 2027-02-15 |
| 8 |  | Lägg på attribut `BILAT` på `F-AMMR-40` | Åtgärden avvisas |
| 9 |  | Lägg på attribut `BILAT` på `F-AMMR-40`, begärd längd 2 weeks | Åtgärden avvisas inte |
| 10 |  | — | `F-AMMR-40`: slut 2027-01-28, längd 2 weeks, egenskap SHORTENED |

### TC-BEV-01 Bevakning: egen varningsgräns och händelse vid varning

**Täcker:** BEV-01, BEV-02, BEV-07. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_bev_01_handelse_vid_varning.yaml`](../tests/tc_bev_01_handelse_vid_varning.yaml). **Ärende:** `T-BEV-1`.

En frist på 10 dagar har en egen varningsgräns på 3 dagar och en händelse som skapas när varningen ges, så att en process kan reagera. Varningen ges vid början av den dag då tre hela dagar återstår.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 10:00 | Skapa frist on demand `T-VARNING` "Frist med händelse vid varning": 10 days, varningsgräns 3 days, händelse vid varning W-PAMINNELSE, stopp E-KLART |  |
| 2 |  | — | `T-VARNING`: slut 2027-03-11, nivå NORMAL |
| 3 | 2027-03-08 23:00 | Flytta klockan | `T-VARNING`: nivå NORMAL |
| 4 |  | — | Varningar för `T-VARNING`: 0 st |
| 5 | 2027-03-09 08:00 | Flytta klockan | `T-VARNING`: nivå WARNING |
| 6 |  | — | Varningar för `T-VARNING`: 1 st, senast 2027-03-09 |
| 7 |  | — | Loggen innehåller "3 dagar eller mindre återstår"<br>Loggen innehåller "händelse W-PAMINNELSE" |
| 8 |  | Registrera händelsen `E-KLART` |  |
| 9 |  | — | `T-VARNING`: status MET |

### TC-CLI-01 Konfiguration, ramverksfilen och kommandoraden

**Täcker:** GEN-03, GEN-07, GEN-08, GEN-09, KAT-01, KAT-02, BER-09, BER-10, ÅT-15, DB-04, API-10, API-13. **Läge:** direkt. **Fil:** [`tests/tc_cli_01_konfiguration.yaml`](../tests/tc_cli_01_konfiguration.yaml). **Ärende:** `CASE`.

Konfigurationen läses in och har en version. En konfiguration där mallarna använder okända följdkategorier avvisas. Ramverksfilen är aktuell mot fristmodellen. Kommandoraden visar mallar med krav och oklarheter, räknar fram slut med förklaring och listar helgdagar per slag. Tjänstedemon kontrollerar konfigurationsversion, utskick och externa id.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 |  | Kör `python -m time_limits config` | Avslutas med kod 0<br>Utskriften innehåller "config 2026.12.1+"<br>Utskriften innehåller "44 templates"<br>Utskriften innehåller "languages sv, en" |
| 2 |  | Kör `python -m time_limits --config tests/fixtures/broken/settings.yaml config` | Avslutas med kod 2<br>Utskriften innehåller "invalid configuration"<br>Utskriften innehåller "unknown consequence category RESPONSIBILITY" |
| 3 |  | Kör `python tools/import_fristmodell.py --check` | Avslutas med kod 0<br>Utskriften innehåller "up to date" |
| 4 |  | Kör `python -m time_limits templates --framework eu-pact` | Avslutas med kod 0<br>Utskriften innehåller "F-AMMR-46"<br>Utskriften innehåller "F-AMMR-69-2"<br>Utskriften innehåller "F-AMMR-63-5" |
| 5 |  | Kör `python -m time_limits template F-AMMR-46` | Avslutas med kod 0<br>Utskriften innehåller "requirement: Underrättelse till den ansvariga staten"<br>Utskriften innehåller "unclear: Texten säger inte" |
| 6 |  | Kör `python -m time_limits calc 2027-06-01 10 days --rule NATIONAL` | Avslutas med kod 0<br>Utskriften innehåller "SE_STATUTORY"<br>Utskriften innehåller "not verified"<br>Utskriften innehåller "2027-06-11 23:59:59" |
| 7 |  | Kör `python -m time_limits calc 2026-10-02 10:00 3 days --rule EU_1182` | Avslutas med kod 0<br>Utskriften innehåller "händelsedag 2026-10-02 räknas inte"<br>Utskriften innehåller "minst 2 arbetsdagar"<br>Utskriften innehåller "2026-10-06 23:59:59" |
| 8 |  | Kör `python -m time_limits holidays 2027 --kinds public,eve` | Avslutas med kod 0<br>Utskriften innehåller "2027-06-25"<br>Utskriften innehåller "Midsommarafton"<br>Utskriften innehåller "2027-03-26"<br>Utskriften innehåller "Långfredagen" |
| 9 |  | Kör `python -m time_limits holidays 2027` | Avslutas med kod 0<br>Utskriften innehåller inte "Midsommarafton" |
| 10 |  | Kör `python -m time_limits --lang en holidays 2027` | Avslutas med kod 0<br>Utskriften innehåller "Good Friday"<br>Utskriften innehåller "Friday" |
| 11 |  | Kör `python -m time_limits service-demo` | Avslutas med kod 0<br>Utskriften innehåller "config 2026.12.1+"<br>Utskriften innehåller "[warning]"<br>Utskriften innehåller "[outcome]"<br>Utskriften innehåller "external id MV-4711 -> A-1"<br>Utskriften innehåller "OK" |

### TC-DB-01 Tjänsten: nästa tidpunkt, schemaläggning (tick) och outbox

**Täcker:** API-05, DB-02, DB-05. **Läge:** tjänst. **Fil:** [`tests/tc_db_01_tick_outbox.yaml`](../tests/tc_db_01_tick_outbox.yaml). **Ärende:** `T-DB-1`.

Ärendet sparar när nästa sak händer. Schemaläggaren anropar tick, som bara flyttar klockan för ärenden där något är på tur. Varningen och följden hamnar i outboxen, en gång var.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2026-10-02 10:00 | Skapa frist `F-SCR-8-4` med startpunkt `S-OMHÄNDT` |  |
| 2 |  | — | Ärendet: nästa tidpunkt 2026-10-05 00:00, kommandon i loggen 2 |
| 3 | 2026-10-04 08:00 | Schemaläggaren anropar `tick` |  |
| 4 |  | — | Ärendet: kommandon i loggen 2, klocka 2026-10-02 10:00 |
| 5 |  | — | Outboxen har 0 meddelanden |
| 6 | 2026-10-05 08:00 | Schemaläggaren anropar `tick` |  |
| 7 |  | — | Ärendet: kommandon i loggen 3, klocka 2026-10-05 08:00, nästa tidpunkt 2026-10-06 23:59 |
| 8 |  | — | Outboxen har 1 meddelanden: warning |
| 9 | 2026-10-07 08:00 | Schemaläggaren anropar `tick` |  |
| 10 |  | — | Ärendet: kommandon i loggen 4, nästa tidpunkt — |
| 11 |  | — | Outboxen har 2 meddelanden: warning, outcome |
| 12 |  | — | `F-SCR-8-4`: status EXPIRED |
| 13 | 2026-10-08 08:00 | Schemaläggaren anropar `tick` |  |
| 14 |  | — | Ärendet: kommandon i loggen 4 |
| 15 |  | — | Outboxen har 2 meddelanden |

### TC-DB-02 Tjänsten: bakdaterad frist, följd och återkallad följd i outboxen

**Täcker:** FR-09, FR-10, DB-05. **Läge:** tjänst. **Fil:** [`tests/tc_db_02_aterkallad_folj.yaml`](../tests/tc_db_02_aterkallad_folj.yaml). **Ärende:** `T-DB-2`.

Eurodac-fristen registreras i efterhand med en startpunkt fyra dagar bakåt. Den har redan passerats, så varningen och följden skapas direkt med rätt tid. En bakdaterad överföring visar att fristen hölls. Följden återkallas, och prenumeranterna får ett meddelande om det.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-10 13:00 | Skapa frist `F-EUR-22` med startpunkt `S-OMHÄND`, inträffade 2027-03-06 09:00 (bakdaterad) | Loggen innehåller "fristen hade redan passerats" |
| 2 |  | — | `F-EUR-22`: status OVERDUE, slut 2027-03-09 10:00 |
| 3 |  | — | Outboxen har 2 meddelanden: warning, outcome |
| 4 |  | Registrera händelsen `E-EURODAC-ÖVERFÖRT`, inträffade 2027-03-07 15:00 (bakdaterad) | Loggen innehåller "följden återkallad" |
| 5 |  | — | `F-EUR-22`: status MET |
| 6 |  | — | Följder för `F-EUR-22`: 0 st |
| 7 |  | — | Outboxen har 3 meddelanden: warning, outcome, retraction |

### TC-FR-01 Startpunkt som redan inträffat, försenad frist och sökning

**Täcker:** FR-02, FR-03, FR-08, FÖ-02. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_fr_01_livscykel.yaml`](../tests/tc_fr_01_livscykel.yaml). **Ärende:** `T-FR-1`.

Inlämnandet är registrerat innan fristen för upptagande skapas, så den startar direkt från inlämnandet. Beslutsfristen väntar på godtagandet. Den har ingen angiven följd och blir försenad (OVERDUE) när den passeras. Ett sent beslut uppfyller den sent.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 10:00 | Registrera händelsen `S-INL` |  |
| 2 |  | Skapa frist `F-APR-35-1`, vänta på startpunkten |  |
| 3 |  | — | `F-APR-35-1`: status RUNNING, slut 2027-05-03 |
| 4 |  | Skapa frist `F-AMMR-42`, vänta på startpunkten |  |
| 5 |  | — | `F-AMMR-42`: status PENDING, slut — |
| 6 | 2027-03-05 10:00 | Registrera händelsen `S-GODT` |  |
| 7 |  | — | `F-AMMR-42`: status RUNNING, slut 2027-03-19 |
| 8 | 2027-03-20 10:00 | Flytta klockan | `F-AMMR-42`: status OVERDUE, nivå EXPIRED |
| 9 |  | — | Följder för `F-AMMR-42`: 1 st med status OVERDUE, senast 2027-03-19 |
| 10 |  | — | Sökning på status OVERDUE ger 1 frist(er) |
| 11 |  | — | Sökning på references domain_end=RESPONSIBILITY ger 1 frist(er) |
| 12 |  | — | Sökning på template F-A*, status ['RUNNING', 'OVERDUE'] ger 2 frist(er) |
| 13 | 2027-03-22 10:00 | Registrera händelsen `E-ÖVERFÖRINGSBESLUT` |  |
| 14 |  | — | `F-AMMR-42`: status MET_LATE |
| 15 |  | Registrera händelsen `E-BESLUT-UPPTAGANDE` |  |
| 16 |  | — | `F-APR-35-1`: status MET |

### TC-GEN-01 Referenser och språk

**Täcker:** GEN-05, FR-08. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_gen_01_referenser_sprak.yaml`](../tests/tc_gen_01_referenser_sprak.yaml). **Ärende:** `T-GEN-1`.

En frist får egna referenser utöver mallens. Ett värde som inte är tillåtet och en okänd referenstyp avvisas. Sökning på referenser hittar fristen. Utskriften är på engelska, men EU-paktens mallnamn är svenska eftersom fristmodellen bara har svenska texter.

**Förutsättningar:** språk `en`.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:00 | Skapa frist `F-AMMR-46` med startpunkt `S-GODT`, referenser flow_start=DUBLIN-17, role=OUT | Loggen innehåller "created: Överföring" |
| 2 |  | Skapa frist `F-AMMR-42`, referenser role=SIDEWAYS | Fel `InvalidRequest` med "role='SIDEWAYS' is not in the catalog roles". Inget sparas |
| 3 |  | Skapa frist `F-AMMR-42`, referenser colour=red | Fel `InvalidRequest` med "unknown reference type 'colour'". Inget sparas |
| 4 |  | — | Sökning på references flow_start=DUBLIN-17 ger 1 frist(er) |
| 5 |  | — | Sökning på references domain_end=RESPONSIBILITY, role=OUT ger 1 frist(er) |
| 6 |  | — | Sökning på references flow_start=OTHER ger 0 frist(er) |
| 7 | 2027-08-26 10:00 | Flytta klockan | Loggen innehåller "7 days or less remains" |

### TC-HP-01 Förvar: samma grund startar inte om grundtaket, ny grund ersätter det

**Täcker:** HP-02, HP-04, HP-05. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_hp_01_forvarsgrunder.yaml`](../tests/tc_hp_01_forvarsgrunder.yaml). **Ärende:** `T-HP-1`.

Ett nytt förvarsbeslut med samma grund startar om den nya prövningen (K2) men inte grundtaket (K1). Ett beslut med en ny grund ersätter grundtaket. När förvaret upphävs friges personen och processen stoppar klockorna.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 08:00 | Registrera händelsen `BH-VERKST` (ground=FG-03, applicant=True, child=False, security=False) |  |
| 2 |  | — | `FV-K1-FG-03`: status RUNNING, slut 2028-03-01<br>`FV-K2`: status RUNNING, slut 2027-05-03 |
| 3 | 2027-04-01 08:00 | Registrera händelsen `BH-VERKST` (ground=FG-03, applicant=True, child=False, security=False) | Loggen innehåller "FV-K1-FG-03 löper redan" |
| 4 |  | — | `FV-K1-FG-03`: status RUNNING, slut 2028-03-01<br>`FV-K2`: status RUNNING, slut 2027-06-01 |
| 5 | 2027-04-15 08:00 | Registrera händelsen `BH-VERKST` (ground=FG-09b, applicant=False, child=False, security=False) |  |
| 6 |  | — | `FV-K1-FG-03`: status SUPERSEDED<br>`FV-K1-FG-09b`: status RUNNING, slut 2027-10-15<br>`FV-K2`: status RUNNING, slut 2027-06-15 |
| 7 | 2027-05-01 08:00 | Registrera händelsen `BH-UPPHÄVT` |  |
| 8 |  | — | `FV-K1-FG-09b`: status STOPPED<br>`FV-K2`: status STOPPED |
| 9 |  | — | Räknaren `FV-K5` når taket — (ingen pågående period) |

### TC-SR-01 Räknare: högre tak vid synnerliga skäl

**Täcker:** SR-01, SR-02. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_sr_01_hogre_tak.yaml`](../tests/tc_sr_01_hogre_tak.yaml). **Ärende:** `T-SR-1`.

Ett barn i ett säkerhetsärende får hållas i förvar högst tre månader sammanlagt. Vid synnerliga skäl är taket sex månader (UtlL 10:13 andra st.). Räknaren visar när det nya taket nås.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 08:00 | Registrera händelsen `BH-VERKST` (ground=FG-09b, applicant=False, child=True, security=True) |  |
| 2 |  | — | Räknaren `FV-BARNSÄK` når taket 2027-06-01 |
| 3 | 2027-03-10 08:00 | Registrera händelsen `BH-SYNN-BARNSÄK` |  |
| 4 |  | — | Räknaren `FV-BARNSÄK` når taket 2027-09-01 |
| 5 | 2027-03-20 08:00 | Flytta klockan | Följder: 0 st, kategori PROHIBITION |

### TC-STA-01 Statistik: direktdata, historik, nyckeltal, dygnsräkning och rättelse i efterhand

**Täcker:** STA-01, STA-02, STA-03, STA-04, STA-05, STA-06, STA-07, STA-08. **Läge:** tjänst. **Fil:** [`tests/tc_sta_01_statistik.yaml`](../tests/tc_sta_01_statistik.yaml). **Ärende:** `T-STA-1`.

Fyra frister i ett ärende. Screeningen hålls. Beslutsfristen om överföring passeras och uppfylls sent. Överföringsfristen förlängs. Eurodac-fristen registreras i efterhand som redan passerad, och polisen visar senare att den hölls. Statistiksystemet frågar efter nyckeltal, läget nu, historiken och dygnsräkningen. Nyckeltalen "som de såg ut" den 10 mars visar Eurodac-fristen som försenad, och nyckeltalen i dag visar den som uppfylld.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 10:00 | Skapa frist `F-SCR-8-4` med startpunkt `S-OMHÄNDT`, som klient `mv-case-system` |  |
| 2 |  | Skapa frist `F-AMMR-42`, vänta på startpunkten, som klient `mv-case-system` |  |
| 3 |  | Skapa frist `F-AMMR-46` med startpunkt `S-GODT`, som klient `mv-case-system` |  |
| 4 | 2027-03-02 09:00 | Registrera händelsen `S-GODT`, som klient `mv-case-system`, (Beslutsfristen startar: 2 veckor, slut 16 mars) |  |
| 5 |  | Lägg på attribut `FRIHETSB` på `F-AMMR-46`, begärd längd 9 months, som klient `mv-case-system` |  |
| 6 | 2027-03-03 15:00 | Registrera händelsen `E-SCREENING-KLAR`, som klient `mv-case-system`, (Screeningen (3 dagar från 1 mars, slut 4 mars) hålls) |  |
| 7 | 2027-03-10 13:00 | Skapa frist `F-EUR-22` med startpunkt `S-OMHÄND`, inträffade 2027-03-06 09:00 (bakdaterad), som klient `mv-case-system`, (72 timmar från nästa hela timme: slut 9 mars 10:00, redan passerad) |  |
| 8 | 2027-03-10 23:00 | Dygnsräkning (`daily_rollup`) |  |
| 9 |  | — | Nyckeltal (since 2027-03-01, until 2027-04-01, group_by template, as_of 2027-03-10 23:00). Raden template=F-EUR-22: overdue=1, met=0, decided=1, met_in_time_rate=0.0 |
| 10 | 2027-03-11 09:00 | Registrera händelsen `E-EURODAC-ÖVERFÖRT`, inträffade 2027-03-07 15:00 (bakdaterad), som klient `police` |  |
| 11 | 2027-03-20 10:00 | Registrera händelsen `E-ÖVERFÖRINGSBESLUT`, som klient `mv-case-system`, (Klockan hoppar från 11 till 20 mars: fristen passeras 16 mars och uppfylls sent i samma kommando) |  |
| 12 | 2027-03-20 23:00 | Dygnsräkning (`daily_rollup`) |  |
| 13 |  | — | Nyckeltal (since 2027-03-01, until 2027-04-01, group_by template). Raden template=F-EUR-22: met=1, overdue=0, retracted=1, decided=1, met_in_time_rate=1.0, lead_days_median=1.25 |
| 14 |  | — | Nyckeltal (since 2027-03-01, until 2027-04-01, group_by template). Raden template=F-AMMR-42: met_late=1, decided=1, met_in_time_rate=0.0, lead_days_median=18.04, warning=1 |
| 15 |  | — | Nyckeltal (since 2027-03-01, until 2027-04-01, group_by template). Raden template=F-SCR-8-4: met=1, decided=1, met_in_time_rate=1.0, lead_days_median=2.21 |
| 16 |  | — | Nyckeltal (since 2027-03-01, until 2027-04-01, group_by template). Raden template=F-AMMR-46: extended=1, action_applied=1, decided=0, met_in_time_rate=None |
| 17 |  | — | Nyckeltal (since 2027-03-01, until 2027-04-01, group_by client). Raden client=police: met=1, retracted=1, backdated_event=1 |
| 18 |  | — | Historik (events overdue): 2 rader |
| 19 |  | — | Historik (events overdue, time registered, since 2027-03-11): 1 rader (Bara beslutsfristen: Eurodac-fristens försening registrerades 10 mars) |
| 20 |  | — | Historik (events backdated_event). Raden client=police: occurred_at=2027-03-07 15:00:00, registered_at=2027-03-11 09:00:00, data.delay_days=3.75 |
| 21 |  | — | Läget nu (group_by status, at 2027-03-20 23:00): 3 rader. Raden status=RUNNING: count=1 |
| 22 |  | — | Läget nu (group_by ref.domain_end, at 2027-03-20 23:00). Raden ref.domain_end=RESPONSIBILITY: count=2 |
| 23 |  | — | Dygnsräkning (since 2027-03-10, until 2027-03-20, group_by status): 6 rader. Raden day=2027-03-10, status=OVERDUE: count=1 |
| 24 |  | — | Dygnsräkning (since 2027-03-10, until 2027-03-20, group_by status). Raden day=2027-03-20, status=MET_LATE: count=1 |
| 25 |  | — | Direktdata (at 2027-03-20 23:00): 4 rader. Metadata: pseudonymized=True, definitions=stats-1 |
| 26 |  | — | Direktdata (at 2027-03-20 23:00, filters template=F-AMMR-46). Raden template=F-AMMR-46: status=RUNNING, level=NORMAL, flags=['EXTENDED'], end=2027-12-01 23:59:59 (Startade 1 mars när den skapades. 9 månader ger 1 december) |
| 27 |  | — | Nyckeltal som klient `mv-case-system`: fel `NotAllowed` |

### TC-STA-02 Statistik: pseudonymer och dolda små antal

**Täcker:** STA-09, STA-10. **Läge:** tjänst. **Fil:** [`tests/tc_sta_02_skydd.yaml`](../tests/tc_sta_02_skydd.yaml). **Ärende:** `T-STA-2`.

Ärende-id visas aldrig i statistiken, bara en pseudonym. Med min_count 2 döljs grupper med ett enda fall i sammanställningarna, men inte i direktdata och historik, som är radvisa och pseudonyma.

**Förutsättningar:** statistikinställningar min_count=2.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 10:00 | Skapa frist `F-SCR-8-4` med startpunkt `S-OMHÄNDT` |  |
| 2 |  | Skapa frist `F-SCR-8-3` med startpunkt `S-OMHÄND` |  |
| 3 |  | Skapa frist `F-AMMR-46` med startpunkt `S-GODT` |  |
| 4 |  | — | Läget nu (group_by domain, at 2027-03-01 12:00): 1 rader: count=3 (domain finns inte som dimension: alla tre hamnar i samma grupp) |
| 5 |  | — | Läget nu (group_by ref.domain_start, at 2027-03-01 12:00). Raden ref.domain_start=SCREENING: count=2 |
| 6 |  | — | Läget nu (group_by ref.domain_start, at 2027-03-01 12:00). Raden ref.domain_start=RESPONSIBILITY: suppressed=True, count=None |
| 7 |  | — | Direktdata (at 2027-03-01 12:00): 3 rader |
| 8 |  | — | Historik (events created): 3 rader |
| 9 |  | — | Historik. Svaret innehåller inte "T-STA-2" (Ärende-id:t finns ingenstans i historiken) |
| 10 |  | — | Direktdata (at 2027-03-01 12:00). Svaret innehåller inte "T-STA-2" |

### TC-UIS-01 Mall från gränssnittet: utkast, publicering, versioner och texter

**Täcker:** GEN-10, GEN-11, UIS-01, UIS-02, UIS-03, UIS-04, UIS-05. **Läge:** tjänst. **Fil:** [`tests/tc_uis_01_mall_fran_granssnitt.yaml`](../tests/tc_uis_01_mall_fran_granssnitt.yaml). **Ärende:** `T-UIS-1`.

En verksamhetsadministratör lägger upp en egen frist i gränssnittet: kortnamn, beskrivande text, processlista start och stopp, en aktivitet som ännu inte finns i katalogen, startpunkt, stopphändelse och en åtgärdsmeny. Mallen sparas som utkast, kontrolleras och publiceras. En frist skapas från version 1. Version 2 får en annan längd. Den första fristen räknas fortfarande enligt version 1, också när ärendet spelas upp från kommandologgen.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:00 | Spara mallen `T-MANUELL` "Försök" som utkast, som klient `courts` | Fel `NotAllowed` med "templates manage". Inget sparas |
| 2 |  | Spara mallen `F-AMMR-46` "Krock med konfigurationen" som utkast: 1 days, som klient `time-limits-ui` | Fel `InvalidRequest` med "taken by the configuration". Inget sparas |
| 3 |  | Spara mallen `T-MANUELL` "Fel kategori" som utkast: 1 days, som klient `time-limits-ui` | Fel `InvalidRequest` med "unknown consequence category NOTHING". Inget sparas |
| 4 |  | Spara mallen `T-MANUELL` "Okänd nyckel" som utkast: 1 days, som klient `time-limits-ui` | Fel `InvalidRequest` med "unknown keys". Inget sparas |
| 5 |  | Spara mallen `T-MANUELL` "Manuell kompletteringsfrist" som utkast: 10 days, 2 åtgärder, som klient `time-limits-ui`, (Version 1) |  |
| 6 |  | — | Katalogen har inte mallen `T-MANUELL` |
| 7 |  | Skapa frist `T-MANUELL` med startpunkt `S-INL` | Fel `InvalidRequest` med "no published version". Inget sparas |
| 8 |  | Publicera mallen `T-MANUELL`, som klient `time-limits-ui` |  |
| 9 |  | — | Katalogen har mallen `T-MANUELL`: version 1, status published, origin service, name Manuell kompletteringsfrist, åtgärder med texten "Komplexitet", domain_start har texten "Registrering", domain_end har texten "Asylförfarande", activity_start har texten — (okänt id) |
| 10 |  | Skapa frist `T-MANUELL` med startpunkt `S-INL` |  |
| 11 |  | — | `T-MANUELL`: status RUNNING, slut 2027-03-11 |
| 12 |  | — | Texter för `T-MANUELL`: mallversion 1, beskrivande text, domain_start: "Registrering", domain_end: "Asylförfarande", activity_start: — (okänt id) |
| 13 |  | Spara mallen `T-MANUELL` "Manuell kompletteringsfrist" som utkast: 3 weeks, 1 åtgärder, som klient `time-limits-ui`, (Version 2: tre veckor) |  |
| 14 |  | Publicera mallen `T-MANUELL`, som klient `time-limits-ui` |  |
| 15 |  | — | Katalogen har mallen `T-MANUELL`: version 2, status published |
| 16 |  | Skapa frist `T-MANUELL` med startpunkt `S-INL` |  |
| 17 |  | — | `T-MANUELL`: typ ORDINARY, slut 2027-03-11<br>`T-MANUELL`: typ ORDINARY, slut 2027-03-22 |
| 18 |  | Lägg på attribut `KOMPLEX` på `T-MANUELL` |  |
| 19 |  | (3 veckor + 5 dagar = 26 dagar, till lördag 27 mars. 28 mars är påskdagen och 29 mars annandag påsk) | `T-MANUELL`: typ ORDINARY, slut 2027-03-30, längd 26 days, egenskap EXTENDED |
| 20 |  | — | Sökning på text kompletteringsfrist ger 2 frist(er) |
| 21 |  | — | Sökning på text kompletteringsfrist, due_before 2027-03-15 ger 1 frist(er) |
| 22 |  | — | Sökning på flags EXTENDED ger 1 frist(er) |
| 23 |  | — | Sökning på references activity_start=AKT-KOMPLETTERA ger 1 frist(er) |
| 24 | 2027-03-10 08:00 | Flytta klockan | Sökning på level WARNING ger 1 frist(er) |
| 25 |  | Avveckla mallen `T-MANUELL`, som klient `time-limits-ui` |  |
| 26 |  | — | Katalogen har mallen `T-MANUELL`: status retired |
| 27 |  | Skapa frist `T-MANUELL` med startpunkt `S-INL` | Fel `InvalidRequest` med "no published version". Inget sparas |

### TC-UIS-02 Texter för id:n i konfigurationens mallar, och id som saknas i katalogen

**Täcker:** GEN-10, UIS-02. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_uis_02_texter_konfiguration.yaml`](../tests/tc_uis_02_texter_konfiguration.yaml). **Ärende:** `T-UIS-2`.

Varje id i en frist har en text i valt språk: processlistor, roll, startpunkt, stopphändelse och attribut. Ett flöde som inte finns i katalogen godtas, eftersom katalogen över flöden inte är strikt, men det har ingen text. Gränssnittet visar då id:t och markerar det som okänt.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:00 | Skapa frist `F-AMMR-46` med startpunkt `S-GODT`, referenser role=OUT, flow_start=FLODE-SOM-INTE-FINNS |  |
| 2 |  | Lägg på attribut `AVVIK` på `F-AMMR-46` |  |
| 3 |  | — | Texter för `F-AMMR-46`: domain_start: "Ansvar", domain_end: "Ansvar", role: "UT (Sverige anmodar eller överför)", flow_start: — (okänt id), E-ÖVERFÖRD: "Personen har överförts", AVVIK: "Avvikit" |
| 4 |  | Skapa frist `F-AMMR-42`, referenser domain_start=MÅNEN | Fel `InvalidRequest` med "is not in the catalog domains". Inget sparas |

### TC-ÅT-01 Attribut på en frist som inte har startat, begärd längd och tak

**Täcker:** ÅT-02, ÅT-13. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_at_01_vantande_attribut_tak.yaml`](../tests/tc_at_01_vantande_attribut_tak.yaml). **Ärende:** `T-AT-1`.

Överföringsfristen väntar på godtagandet. Ett attribut (frihetsberövad, högst ett år) med begärd längd 9 månader sparas och tillämpas när fristen startar. En begärd längd över taket avvisas, och en längd i veckor kan inte jämföras med taket i år.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:00 | Skapa frist `F-AMMR-46`, vänta på startpunkten |  |
| 2 |  | Lägg på attribut `FRIHETSB` på `F-AMMR-46`, begärd längd 9 months | Loggen innehåller "fristen har inte startat" |
| 3 |  | — | `F-AMMR-46`: status PENDING |
| 4 | 2027-03-02 10:00 | Registrera händelsen `S-GODT` |  |
| 5 |  | — | `F-AMMR-46`: status RUNNING, slut 2027-12-02, längd 9 months, egenskap EXTENDED |
| 6 | 2027-03-10 10:00 | Lägg på attribut `FRIHETSB` på `F-AMMR-46`, begärd längd 2 years | Åtgärden avvisas<br>Loggen innehåller "överstiger taket" |
| 7 |  | Lägg på attribut `FRIHETSB` på `F-AMMR-46`, begärd längd 3 weeks | Åtgärden avvisas<br>Loggen innehåller "kan inte jämföras" |
| 8 |  | — | `F-AMMR-46`: slut 2027-12-02 |

### TC-ÅT-02 Attribut utan påverkan, och följd som vilar till en händelse

**Täcker:** ÅT-09, ÅT-10, FÖ-01. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_at_02_ingen_paverkan_folj_vilar.yaml`](../tests/tc_at_02_ingen_paverkan_folj_vilar.yaml). **Ärende:** `T-AT-2`.

Ett driftsavbrott förlänger inte fristen för framställan (2025/2055 art. 6.3). Attributet avvisas med en förklaring. För ett ensamkommande barn fortsätter förfarandet efter fristen (AMMR 39.1 fjärde st.): när fristen passeras vilar följden till det första beslutet i sak.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-01-11 10:00 | Skapa frist `F-AMMR-39` med startpunkt `S-REG` |  |
| 2 |  | — | `F-AMMR-39`: slut 2027-03-11 |
| 3 |  | Lägg på attribut `DRIFT` på `F-AMMR-39` | Åtgärden avvisas<br>Loggen innehåller "ingen påverkan på fristen" |
| 4 |  | Lägg på attribut `UAM` på `F-AMMR-39` | Åtgärden avvisas inte<br>Loggen innehåller "följden inträder inte förrän H-FÖRSTBESL" |
| 5 | 2027-03-12 10:00 | Flytta klockan | `F-AMMR-39`: status CONSEQUENCE_PENDING, nivå EXPIRED |
| 6 |  | — | Följder för `F-AMMR-39`: 1 st med status CONSEQUENCE_PENDING, senast 2027-03-11 |
| 7 | 2027-04-01 10:00 | Registrera händelsen `H-FÖRSTBESL` |  |
| 8 |  | — | `F-AMMR-39`: status EXPIRED |
| 9 |  | — | Följder för `F-AMMR-39`: 1 st med status EXPIRED, kategori RESPONSIBILITY, senast 2027-04-01 |

### TC-ÅT-03 Frist som gäller till en händelse

**Täcker:** ÅT-12. **Läge:** direkt och tjänst. **Fil:** [`tests/tc_at_03_till_handelse.yaml`](../tests/tc_at_03_till_handelse.yaml). **Ärende:** `T-AT-3`.

Ansvaret upphör 15 månader efter gränsförfarandet (AMMR 37.2). Pågår ett återtagande gäller fristen tills återtagandet är slutfört (37.3). Fristen har då inget slut förrän händelsen kommer.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-02-01 10:00 | Skapa frist `F-AMMR-37` med startpunkt `S-SLUTGR` |  |
| 2 |  | — | `F-AMMR-37`: slut 2028-05-02 |
| 3 |  | Lägg på attribut `ÅTERTPÅG` på `F-AMMR-37` | Åtgärden avvisas inte |
| 4 |  | — | `F-AMMR-37`: status RUNNING, slut —, egenskap OPEN_ENDED |
| 5 | 2028-06-01 10:00 | Flytta klockan | `F-AMMR-37`: status RUNNING, slut — |
| 6 | 2028-06-10 12:00 | Registrera händelsen `H-ÅTERTKLAR` |  |
| 7 |  | — | `F-AMMR-37`: status EXPIRED, slut 2028-06-10 12:00 |
| 8 |  | — | Följder för `F-AMMR-37`: 1 st, kategori RESPONSIBILITY, senast 2028-06-10 |

### EX-01 AMMR 46.2: överföring när personen avviker

**Täcker:** ÅT-04, FÖ-01, HP-01, SP-01. **Läge:** direkt och tjänst. **Fil:** [`examples/01_overforing_avvikande.yaml`](../examples/01_overforing_avvikande.yaml). **Ärende:** `A-1`.

Framställan godtas 1 mars 2027. Personen avviker, och Sverige underrättar den ansvariga staten 15 maj 2027. Förlängningen räknas från underrättelsen och är högst tre år. Underrättelsen blir en ny startpunkt, så förlängningen blir en ny frist.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:00 | Skapa frist `F-AMMR-46` med startpunkt `S-GODT` |  |
| 2 |  | — | `F-AMMR-46`: status RUNNING, slut 2027-09-01 |
| 3 | 2027-05-10 | Lägg på attribut `AVVIK` på `F-AMMR-46` |  |
| 4 |  | — | `F-AMMR-46`: typ SUCCESSOR, status PENDING |
| 5 | 2027-05-15 10:00 | Registrera händelsen `S-UNDERR` |  |
| 6 |  | — | `F-AMMR-46`: status RUNNING, slut 2030-05-15, längd 3 years |
| 7 |  | — | `F-AMMR-46`: typ ORDINARY, status SUPERSEDED |
| 8 | 2030-05-20 | Skriv ut rapporten |  |
| 9 |  | — | Följder: 1 st, kategori RESPONSIBILITY, senast 2030-05-15 |

### EX-02 AMMR 46.2: underrättelsen kommer för sent

**Täcker:** ÅT-04, FÖ-01. **Läge:** direkt och tjänst. **Fil:** [`examples/02_underrattelse_for_sent.yaml`](../examples/02_underrattelse_for_sent.yaml). **Ärende:** `A-2`.

Underrättelsen om avvikandet ska skickas inom sexmånadersperioden (2025/2055 art. 28.3). Här kommer den aldrig. Sexmånadersfristen går ut, ansvaret övergår, och den väntande treårsfristen avbryts.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:00 | Skapa frist `F-AMMR-46` med startpunkt `S-GODT` |  |
| 2 | 2027-06-01 | Lägg på attribut `AVVIK` på `F-AMMR-46` |  |
| 3 | 2027-09-02 | Skriv ut rapporten |  |
| 4 |  | — | `F-AMMR-46`: typ ORDINARY, status EXPIRED, slut 2027-09-01 |
| 5 |  | — | `F-AMMR-46`: typ SUCCESSOR, status CANCELLED |
| 6 |  | — | Följder: 1 st, kategori RESPONSIBILITY, senast 2027-09-01 |

### EX-03 AMMR 43.3 och 46.1: begärd och beviljad suspensiv verkan

**Täcker:** ÅT-01, ÅT-05, ÅT-07. **Läge:** direkt och tjänst. **Fil:** [`examples/03_suspensiv_verkan.yaml`](../examples/03_suspensiv_verkan.yaml). **Ärende:** `A-3`.

Personen begär suspensiv verkan. Medan domstolen prövar begäran får överföringen inte verkställas, men fristen löper (uppskjutande). Domstolen beviljar suspensiv verkan. Fristen fryses: en ny full frist på sex månader räknas från det slutliga beslutet.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:00 | Skapa frist `F-AMMR-46` med startpunkt `S-GODT` |  |
| 2 | 2027-03-20 | Lägg på attribut `SUSPBEG` på `F-AMMR-46` |  |
| 3 |  | — | `F-AMMR-46`: status RUNNING, slut 2027-09-01 |
| 4 | 2027-04-01 10:00 | Registrera händelsen `H-DOMSUSP` |  |
| 5 | 2027-04-01 10:05 | Lägg på attribut `SUSP` på `F-AMMR-46` |  |
| 6 | 2027-09-15 | Flytta klockan | `F-AMMR-46`: typ ORDINARY, status FROZEN |
| 7 | 2027-11-10 14:00 | Registrera händelsen `S-SLUTBESL` |  |
| 8 |  | — | `F-AMMR-46`: status RUNNING, slut 2028-05-10 |
| 9 |  | — | `F-AMMR-46`: typ ORDINARY, status SUPERSEDED |
| 10 | 2028-04-20 | Registrera händelsen `E-ÖVERFÖRD` |  |
| 11 |  | — | `F-AMMR-46`: status MET |
| 12 |  | Skriv ut rapporten |  |

### EX-04 AMMR 45.3 och 45.4: förvar, frigivning och återgång

**Täcker:** ÅT-06, FÖ-04. **Läge:** direkt och tjänst. **Fil:** [`examples/04_forvar_atergang.yaml`](../examples/04_forvar_atergang.yaml). **Ärende:** `A-4`.

Personen hålls i förvar. Överföringsfristen förkortas till fem veckor. Den passeras: personen ska friges, och den ordinarie sexmånadersfristen gäller igen (45.4).

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:00 | Skapa frist `F-AMMR-46` med startpunkt `S-GODT` |  |
| 2 |  | Lägg på attribut `FÖRVAR` på `F-AMMR-46` |  |
| 3 |  | — | `F-AMMR-46`: typ BRANCH, status RUNNING, slut 2027-04-05 |
| 4 |  | — | `F-AMMR-46`: typ ORDINARY, status SHADOWED |
| 5 | 2027-04-06 | Skriv ut rapporten |  |
| 6 |  | — | `F-AMMR-46`: typ BRANCH, status EXPIRED |
| 7 |  | — | `F-AMMR-46`: typ ORDINARY, status RUNNING, slut 2027-09-01 |
| 8 |  | — | Följder: 1 st, kategori CEASES, senast 2027-04-05 |
| 9 | 2027-06-01 | Registrera händelsen `E-ÖVERFÖRD` |  |
| 10 |  | — | `F-AMMR-46`: typ ORDINARY, status MET |

### EX-05 APR 35.4–35.7: förlängning, gemensamt tak och uppskjutande

**Täcker:** ÅT-02, ÅT-03, ÅT-07, FR-05, BER-03. **Läge:** direkt och tjänst. **Fil:** [`examples/05_provning_i_sak.yaml`](../examples/05_provning_i_sak.yaml). **Ärende:** `A-5`.

Prövning i sak, sex månader från inlämnandet. Komplexitet ger sex månader till (max 12). Högt tryck har samma tak och kan inte läggas ovanpå. Uppskjutet ärende (osäkert ursprungsland) ger förlängning 0, max 21 månader och översyn var fjärde månad.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-02-01 10:00 | Registrera händelsen `S-INL` |  |
| 2 |  | Skapa frist `F-APR-35-4` med startpunkt `S-INL` |  |
| 3 |  | — | `F-APR-35-4`: slut 2027-08-02 |
| 4 | 2027-07-15 | Lägg på attribut `KOMPLEX` på `F-APR-35-4` |  |
| 5 |  | — | `F-APR-35-4`: slut 2028-02-01, längd 12 months |
| 6 |  | Lägg på attribut `MASSINFL` på `F-APR-35-4` | Åtgärden avvisas |
| 7 | 2027-09-01 | Lägg på attribut `OSÄKURSPR` på `F-APR-35-4` |  |
| 8 |  | — | `F-APR-35-4`: slut 2028-11-01, längd 21 months |
| 9 |  | — | `F-APR-35-4:REVIEW`: slut 2028-01-03 |
| 10 | 2027-12-20 | Registrera händelsen `E-ÖVERSYN` |  |
| 11 |  | — | `F-APR-35-4:REVIEW`: slut 2028-04-20 |
| 12 | 2028-03-15 | Registrera händelsen `E-BESLUT-SAK` |  |
| 13 |  | — | `F-APR-35-4`: status MET |
| 14 |  | Skriv ut rapporten |  |

### EX-06 Screening: 1182/71 art. 3.5 och förkortning efter 72 timmar

**Täcker:** BER-05, BER-03. **Läge:** direkt och tjänst. **Fil:** [`examples/06_screening_1182.yaml`](../examples/06_screening_1182.yaml). **Ärende:** `S-1`.

Screening inom territoriet, tre dagar från en fredag. Enligt 1182/71 art. 3.5 ska fristen omfatta minst två arbetsdagar, så den slutar tisdag i stället för måndag (exemplet på sidan Tidsfrister). Screening vid yttre gräns förkortas till fyra dagar när personen varit vid gränsen i mer än 72 timmar.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2026-10-02 10:00 | Skapa frist `F-SCR-8-4` med startpunkt `S-OMHÄNDT` |  |
| 2 |  | — | `F-SCR-8-4`: slut 2026-10-06 |
| 3 | 2026-10-07 | Skriv ut rapporten |  |
| 4 |  | — | Följder för `F-SCR-8-4`: 1 st, kategori TRANSITION, senast 2026-10-06 |
| 5 | 2026-12-23 08:00 | Skapa frist `F-SCR-8-3` med startpunkt `S-OMHÄND` |  |
| 6 |  | — | `F-SCR-8-3`: slut 2026-12-30 |
| 7 | 2026-12-26 09:00 | Lägg på attribut `GRÄNS72` på `F-SCR-8-3` |  |
| 8 |  | — | `F-SCR-8-3`: slut 2026-12-28 |
| 9 | 2026-12-28 16:00 | Registrera händelsen `E-SCREENING-KLAR` |  |
| 10 |  | — | `F-SCR-8-3`: status MET |

### EX-07 AMMR 40.8: tyst godkännande startar beslut och överföring

**Täcker:** FR-02, FR-07, HP-03. **Läge:** direkt och tjänst. **Fil:** [`examples/07_tyst_godkannande.yaml`](../examples/07_tyst_godkannande.yaml). **Ärende:** `A-7`.

Sverige är anmodad stat och svarar inte inom en månad. Framställan anses godtagen (FIKTION). Motorn skapar händelsen S-GODT, som startar fristerna för beslut om överföring (två veckor) och överföring (sex månader).

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 10:00 | Skapa frist `F-AMMR-40` med startpunkt `S-MOTTFR` |  |
| 2 |  | Skapa frist `F-AMMR-42`, vänta på startpunkten |  |
| 3 |  | Skapa frist `F-AMMR-46`, vänta på startpunkten |  |
| 4 |  | — | `F-AMMR-40`: slut 2027-04-01 |
| 5 |  | — | `F-AMMR-46`: status PENDING |
| 6 | 2027-04-02 | Skriv ut rapporten |  |
| 7 |  | — | `F-AMMR-40`: status EXPIRED |
| 8 |  | — | Följder: 1 st, kategori DEEMED_DECISION, senast 2027-04-01 |
| 9 |  | — | `F-AMMR-42`: status RUNNING, slut 2027-04-15 |
| 10 |  | — | `F-AMMR-46`: status RUNNING, slut 2027-10-01 |

### EX-08 Förvar: sökande, domstolsfrist och utebliven ny prövning

**Täcker:** HP-02, HP-03, HP-04, FR-03, FR-07, FÖ-02, BER-03. **Läge:** direkt och tjänst. **Fil:** [`examples/08_forvar_vuxen_sokande.yaml`](../examples/08_forvar_vuxen_sokande.yaml). **Ärende:** `F-1`.

Förvarsprocessen lyssnar på beslutshändelser. En vuxen sökande tas i förvar på grund FG-03. K1 (12 månader) och K2 (ny prövning inom 2 månader) startar. Överklagandet ger domstolsfristerna 15 och 21 dagar. Domstolen avgör efter 18 dagar. Ingen ny prövning görs, så förvarsbeslutet upphör (10:19) och processen frisläpper personen.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 08:00 | Registrera händelsen `BH-VERKST` (ground=FG-03, applicant=True, child=False, security=False) |  |
| 2 |  | — | `FV-K1-FG-03`: status RUNNING, slut 2028-03-01 |
| 3 |  | — | `FV-K2`: status RUNNING, slut 2027-05-03 |
| 4 | 2027-03-10 09:00 | Registrera händelsen `BH-ÖVERKL` (applicant=True) |  |
| 5 |  | — | `FV-K3-15`: slut 2027-03-25 |
| 6 |  | — | `FV-K3-21`: slut 2027-03-31 |
| 7 | 2027-03-28 11:00 | Registrera händelsen `BH-DOM` |  |
| 8 |  | — | `FV-K3-15`: status MET_LATE |
| 9 |  | — | `FV-K3-21`: status MET |
| 10 | 2027-05-04 | Skriv ut rapporten |  |
| 11 |  | — | `FV-K2`: status EXPIRED |
| 12 |  | — | `FV-K1-FG-03`: status STOPPED |
| 13 |  | — | Följder för `FV-K2`: 1 st, kategori CEASES, senast 2027-05-03 |

### EX-09 Förvar: barn i säkerhetsärende, sammanlagd tid över två perioder

**Täcker:** SR-01, FR-05, FÖ-03, HP-02. **Läge:** direkt och tjänst. **Fil:** [`examples/09_forvar_barn_sakerhet.yaml`](../examples/09_forvar_barn_sakerhet.yaml). **Ärende:** `F-2`.

Ett barn i ett säkerhetsärende får hållas i förvar högst tre månader sammanlagt (10:13 andra st.). Första perioden varar 40 dagar. Efter frigivning och nytt förvar fortsätter räknaren där den slutade. Ny prövning ska ske varje månad (10:17).

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 08:00 | Registrera händelsen `BH-VERKST` (ground=FG-09b, applicant=False, child=True, security=True) |  |
| 2 |  | — | `FV-K2-BARNSÄK`: slut 2027-04-01 |
| 3 |  | — | Räknaren `FV-BARNSÄK` når taket 2027-06-01 |
| 4 | 2027-03-25 10:00 | Registrera händelsen `BH-NYPRÖV` |  |
| 5 |  | — | `FV-K2-BARNSÄK`: slut 2027-04-26 |
| 6 | 2027-04-10 08:00 | Registrera händelsen `BH-FRIGIVEN` |  |
| 7 |  | — | `FV-K2-BARNSÄK`: status STOPPED |
| 8 | 2027-05-01 08:00 | Registrera händelsen `BH-VERKST` (ground=FG-09b, applicant=False, child=True, security=True) |  |
| 9 |  | — | Räknaren `FV-BARNSÄK` når taket 2027-06-22 |
| 10 | 2027-05-28 10:00 | Registrera händelsen `BH-NYPRÖV` |  |
| 11 | 2027-06-23 | Skriv ut rapporten |  |
| 12 |  | — | Följder: 1 st, kategori PROHIBITION, senast 2027-06-22 |

### EX-10 Frister on demand: obestämd frist med mål, och bakåträknad varseltid

**Täcker:** FR-01, FR-04, FR-06, BER-08. **Läge:** direkt och tjänst. **Fil:** [`examples/10_adhoc_och_bakat.yaml`](../examples/10_adhoc_och_bakat.yaml). **Ärende:** `X-1`.

En frist utan siffra ("så snart som möjligt", APR 66.3) får ett internt mål på fem arbetsdagar. Målet är ingen rättslig frist. Underrättelsen om överföringsbeslut vid omfördelning ska ske senast två dagar före överföringen (AMMR 67.10). Den räknas bakåt från den planerade överföringen och flyttas inte till en arbetsdag (1182/71 art. 3.4).

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-06-01 10:00 | Skapa frist on demand `ADHOC-SNARAST` "Skriftligt beslut om återkallelse (så snart som möjligt)": ingen fast längd, mål 5 working_days, stopp E-BESLUT-ÅTERKALLELSE |  |
| 2 |  | — | `ADHOC-SNARAST`: status RUNNING, slut — |
| 3 |  | Skapa frist on demand `ADHOC-VARSEL` "Underrättelse senast två dagar före överföringen": 2 days, start 2027-06-14 09:00, stopp E-UNDERRÄTTAD, räknas bakåt |  |
| 4 |  | — | `ADHOC-VARSEL`: status RUNNING, slut 2027-06-12 |
| 5 | 2027-06-04 15:00 | Registrera händelsen `E-BESLUT-ÅTERKALLELSE` |  |
| 6 |  | — | `ADHOC-SNARAST`: status MET |
| 7 | 2027-06-10 11:00 | Registrera händelsen `E-UNDERRÄTTAD` |  |
| 8 |  | — | `ADHOC-VARSEL`: status MET |
| 9 |  | Skriv ut rapporten |  |

### EX-11 APR 51.2: förlängningar som inte får kombineras, och förfarandebyte vid sårbarhet

**Täcker:** ÅT-08, ÅT-11, BER-03. **Läge:** direkt och tjänst. **Fil:** [`examples/11_gransforfarande_kombination.yaml`](../examples/11_gransforfarande_kombination.yaml). **Ärende:** `B-1`.

Gränsförfarandet förlängs till 16 veckor efter omfördelning. Krisförlängningen till 18 veckor får inte läggas ovanpå (Kris 11.1). Sökanden har särskilda behov som inte kan tillgodoses. Gränsförfarandet upphör, och ordinarie prövning i sak tar vid (APR 53.2).

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 09:00 | Registrera händelsen `S-REG` |  |
| 2 |  | Skapa frist `F-APR-51-2` med startpunkt `S-REG` |  |
| 3 |  | — | `F-APR-51-2`: slut 2027-05-24 |
| 4 | 2027-03-03 10:00 | Registrera händelsen `S-INL` |  |
| 5 | 2027-03-10 | Lägg på attribut `OMFÖRD` på `F-APR-51-2` |  |
| 6 |  | — | `F-APR-51-2`: slut 2027-06-21, längd 16 weeks |
| 7 |  | Lägg på attribut `KRIS` på `F-APR-51-2` | Åtgärden avvisas |
| 8 |  | — | `F-APR-51-2`: slut 2027-06-21 |
| 9 | 2027-04-01 | Lägg på attribut `SÅRBAR` på `F-APR-51-2` |  |
| 10 |  | — | `F-APR-51-2`: status PROCEDURE_CHANGED |
| 11 |  | — | `F-APR-35-4`: status RUNNING, slut 2027-09-03 |
| 12 |  | Skriv ut rapporten |  |

### EX-12 Polisens screening: bakdaterade startpunkter och ansökan hos polisen

**Täcker:** FR-09, FR-10, ÅT-16, BER-06, BER-07, FÖ-02. **Läge:** direkt och tjänst. **Fil:** [`examples/12_polisens_screening_bakdaterad.yaml`](../examples/12_polisens_screening_bakdaterad.yaml). **Ärende:** `P-1`.

Polisen omhändertar personen vid den yttre gränsen lördag 6 mars 2027 kl. 09:00, gör screeningen och tar biometriska uppgifter. Personen ansöker om asyl hos polisen måndag 8 mars. Migrationsverket får ärendet onsdag 10 mars kl. 13:00. Fristerna har då redan börjat löpa och registreras med bakdaterade startpunkter. Eurodac-fristen (72 timmar) har gått ut när den registreras, men den bakdaterade överföringen visar att den hölls. Polisen ska underrätta Migrationsverket inom tre arbetsdagar, och registreringsfristen på fem dagar räknas från att Migrationsverket fick informationen (APR 27.3).

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-10 13:00 | Skapa frist `F-SCR-8-3`, vänta på startpunkten |  |
| 2 |  | Skapa frist `F-EUR-22`, vänta på startpunkten |  |
| 3 |  | Skapa frist `F-APR-27`, vänta på startpunkten |  |
| 4 |  | Skapa frist `F-APR-27-3`, vänta på startpunkten |  |
| 5 |  | Registrera händelsen `S-OMHÄND`, inträffade 2027-03-06 09:00 (bakdaterad) |  |
| 6 |  | — | `F-SCR-8-3`: status RUNNING, slut 2027-03-15 |
| 7 |  | — | `F-EUR-22`: status OVERDUE, slut 2027-03-09 10:00 |
| 8 |  | Registrera händelsen `E-EURODAC-ÖVERFÖRT`, inträffade 2027-03-07 15:00 (bakdaterad) |  |
| 9 |  | — | `F-EUR-22`: status MET |
| 10 |  | — | Följder för `F-EUR-22`: 0 st |
| 11 |  | Registrera händelsen `S-GJORD`, inträffade 2027-03-08 10:00 (bakdaterad) |  |
| 12 |  | — | `F-APR-27-3`: slut 2027-03-11 |
| 13 |  | — | `F-APR-27`: slut 2027-03-15 |
| 14 |  | Lägg på attribut `ANNMYND` på `F-APR-27`, inträffade 2027-03-08 10:00 (bakdaterad) |  |
| 15 | 2027-03-11 09:00 | Registrera händelsen `S-INFOMOTT` |  |
| 16 |  | — | `F-APR-27-3`: status MET |
| 17 |  | — | `F-APR-27`: status RUNNING, slut 2027-03-16 |
| 18 |  | — | `F-APR-27`: typ ORDINARY, status SUPERSEDED |
| 19 | 2027-03-12 14:00 | Registrera händelsen `S-REG` |  |
| 20 |  | — | `F-APR-27`: status MET |
| 21 |  | Skriv ut rapporten |  |

### EX-13 Bevakning: varning när en viss tid återstår, nivå och egenskap

**Täcker:** BEV-01, BEV-02, BEV-03, BEV-04, BEV-05, BEV-06, ÅT-02. **Läge:** direkt och tjänst. **Fil:** [`examples/13_bevakning_och_egenskaper.yaml`](../examples/13_bevakning_och_egenskaper.yaml). **Ärende:** `W-1`.

Varningsgränsen väljs i ordningen: fristens egen, mallens, enhetens, standard (7 dagar). Eurodac (72 timmar) varnar 24 timmar före. Prövning i sak har mallens gräns en månad. Inlämnandet har en egen gräns på 5 dagar. En förlängning flyttar varningen så att den kan komma igen. Egenskapen visar om fristen är förlängd, förkortad eller fryst.

| # | Tid | Åtgärd | Förväntat |
|---|-----|--------|-----------|
| 1 | 2027-03-01 08:30 | Skapa frist `F-EUR-22` med startpunkt `S-OMHÄND` |  |
| 2 | 2027-03-01 09:00 | Skapa frist `F-AMMR-46` med startpunkt `S-GODT` |  |
| 3 |  | Registrera händelsen `S-INL` |  |
| 4 |  | Skapa frist `F-APR-35-4` med startpunkt `S-INL` |  |
| 5 |  | Skapa frist `F-APR-28` med startpunkt `S-REG`, egen varningsgräns 5 days |  |
| 6 |  | Skapa frist `F-AMMR-67-11` med startpunkt `S-OMFBEKR` |  |
| 7 |  | — | `F-AMMR-46`: nivå NORMAL, egenskap NORMAL |
| 8 | 2027-03-02 | Lägg på attribut `PÅSKYND` på `F-APR-35-4` |  |
| 9 |  | — | `F-APR-35-4`: slut 2027-06-01, nivå NORMAL, egenskap SHORTENED |
| 10 | 2027-03-03 10:00 | Flytta klockan | `F-EUR-22`: nivå WARNING |
| 11 |  | — | Varningar för `F-EUR-22`: 1 st, senast 2027-03-03 |
| 12 | 2027-03-03 12:00 | Registrera händelsen `E-EURODAC-ÖVERFÖRT` |  |
| 13 |  | — | `F-EUR-22`: status MET, nivå — |
| 14 | 2027-03-10 | Lägg på attribut `SUSP` på `F-AMMR-67-11` |  |
| 15 |  | — | `F-AMMR-67-11`: typ ORDINARY, status FROZEN, nivå —, egenskap FROZEN |
| 16 | 2027-03-17 09:00 | Flytta klockan | `F-APR-28`: nivå NORMAL |
| 17 | 2027-03-18 09:00 | Flytta klockan | `F-APR-28`: slut 2027-03-22, nivå WARNING |
| 18 |  | — | Varningar för `F-APR-28`: 1 st, senast 2027-03-18 |
| 19 | 2027-03-23 | Flytta klockan | `F-APR-28`: status EXPIRED, nivå EXPIRED |
| 20 | 2027-05-02 08:00 | Flytta klockan | `F-APR-35-4`: nivå WARNING |
| 21 |  | — | Varningar för `F-APR-35-4`: 1 st, senast 2027-05-02 |
| 22 | 2027-05-03 10:00 | Registrera händelsen `S-SLUTBESL` |  |
| 23 |  | — | `F-AMMR-67-11`: status RUNNING, slut 2027-05-31, nivå NORMAL, egenskap FROZEN |
| 24 | 2027-05-20 | Registrera händelsen `E-BESLUT-SAK` |  |
| 25 | 2027-05-25 08:00 | Flytta klockan | `F-AMMR-67-11`: nivå WARNING |
| 26 | 2027-05-26 | Registrera händelsen `E-ÖVERFÖRD-OMF` |  |
| 27 | 2027-08-20 | Flytta klockan | `F-AMMR-46`: slut 2027-09-01, nivå NORMAL |
| 28 | 2027-08-26 10:00 | Flytta klockan | `F-AMMR-46`: nivå WARNING |
| 29 |  | — | Varningar för `F-AMMR-46`: 1 st, senast 2027-08-26 |
| 30 | 2027-08-27 | Lägg på attribut `FRIHETSB` på `F-AMMR-46`, begärd längd 9 months |  |
| 31 |  | — | `F-AMMR-46`: slut 2027-12-01, nivå NORMAL, egenskap EXTENDED |
| 32 | 2027-11-25 08:00 | Flytta klockan | `F-AMMR-46`: nivå WARNING |
| 33 |  | — | Varningar för `F-AMMR-46`: 2 st, senast 2027-11-25 |
| 34 | 2027-12-02 | Flytta klockan | `F-AMMR-46`: status EXPIRED, nivå EXPIRED, egenskap EXTENDED |
| 35 |  | Skriv ut rapporten |  |

