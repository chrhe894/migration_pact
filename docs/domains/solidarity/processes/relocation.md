---
tags:
  - omfördelning
  - solidaritet
  - process
---


# PROC-SOL-001

# Omfördelning (översikt)

## Trigger

En medlemsstat har konstaterats vara utsatt för migrationstryck och solidaritetspoolen har aktiverats.

---

## Resultat

Sökande eller person med internationellt skydd har omfördelats till en bidragande stat som tar emot personen och blir ansvarig enligt [art. 68](../articles/ammr-068.md).

---

## Två flöden: UT och IN

Omfördelning ser olika ut beroende på om staten **skickar** eller **tar emot**. Rollerna har olika steg, olika frister och olika skyldigheter, och därför finns ett flöde per roll.

| Flöde | Staten är | AMMR-term | Process | Kärnan |
|-------|-----------|-----------|---------|--------|
| **UT** | Utsatt stat som skickar | Gynnad medlemsstat (i repot även förmånsstat) | [PROC-SOL-002 Omfördelning UT](relocation-out.md) | Kontrollera hot, identifiera, översända uppgifter, besluta om och verkställa överföring |
| **IN** | Bidragande stat som tar emot | Omfördelningsmedlemsstat | [PROC-SOL-003 Omfördelning IN](relocation-in.md) | Granska, bekräfta eller meddela hot, ombesörja ankomst, fastställa ansvar |

---

## Samspel

<object type="image/svg+xml" data="../diagrams/relocation.svg" width="100%"></object>

Källa: [`relocation.pu`](../diagrams/relocation.pu)

---

## Tidsfrister i samspel

Fristerna ligger hos olika stater. Kolumnen *Vem* visar vilket flöde som äger fristen.

| Steg | Vem | Frist | Startar | Fristtyp | Källa |
|------|-----|-------|---------|----------|-------|
| Översända uppgifter | UT | Så snart som möjligt | — | — | [art. 67.7](../articles/ammr-067.md) |
| **Besked** (bekräftelse eller hot) | IN | **1 vecka** (undantagsvis högst 2, uppskjutande meddelas inom 1 v). Tystnad = bekräftelse | Mottagandet av informationen | Svarsfrist | [art. 67.9](../articles/ammr-067.md) |
| **Överföringsbeslut** | UT | **1 vecka** | Bekräftelsen | Motsvarar [ATB](../../../shared/time-limits/concepts/fristtyp-accept-till-beslut.md) | [art. 67.10](../articles/ammr-067.md) |
| Underrättelse till personen | UT | Senast **2 dagar** (sökande) / **1 vecka** (skyddade) före överföring | Räknas baklänges | — | [art. 67.10](../articles/ammr-067.md) |
| **Överföring verkställd** | UT | **4 veckor**. Kan frysas vid suspensiv verkan (art. 43.3) | Bekräftelsen (eller slutligt beslut) | [ATÖ](../../../shared/time-limits/concepts/fristtyp-accept-till-overforing.md) | [art. 67.11](../articles/ammr-067.md) |
| Underrätta om ankomst / utebliven ankomst | IN | Ingen frist angiven | — | — | [art. 68.1](../articles/ammr-068.md) |

---

## Alternativt flöde — hot mot den inre säkerheten

Grunden i art. 67 är **hot mot den inre säkerheten**, och den kontrolleras av båda staterna:

- **UT** ska säkerställa att det inte finns rimliga skäl att anse personen som hot innan förfarandet tillämpas (p. 2). Finns det, avslutas förfarandet och personen utesluts från all framtida omfördelning eller överföring.
- **IN** granskar uppgifterna (p. 8). Bekräftas hotet, underrättar IN den gynnade staten inom en vecka och personen omfördelas inte (p. 9).

Art. 67 kopplar inte detta till ansvarskompensation.

---

## Alternativt flöde — sårbara personer först

Vid omfördelning ska medlemsstaterna i första hand överväga omfördelning av sårbara personer ([AMMR art. 60.4](../articles/ammr-060.md)). Samma sak gäller omfördelning vid kris ([krisförordningen art. 8.2](../../crisis/articles/crisis-008.md)). Inför överföringen gäller samma informationsutbyte om särskilda behov och hälsa som vid överföring i ansvarsförfarandet (AMMR art. 48 och 50, se [PROC-RES-001](../../responsibility/processes/determine-responsible-member-state.md#alternativt-flode-sarskilda-behov-infor-overforing)). Fristerna ändras inte.

---

## Separat spår — ansvarskompensation

Ansvarskompensation ([art. 63](../articles/ammr-063.md)) är ett **eget alternativ** till omfördelning, inte en följd av en säkerhetsvägran. Den bidragande staten tar ansvar för att pröva ansökningar som den gynnade staten är ansvarig för. Ingen person flyttas, så fristerna för överföringsbeslut och överföring (art. 67.10–67.11, [ATB](../../../shared/time-limits/concepts/fristtyp-accept-till-beslut.md), [ATÖ](../../../shared/time-limits/concepts/fristtyp-accept-till-overforing.md)) gäller inte.

Det finns två spår, och de har olika utlösare och frister.

| | Frivilligt | Obligatoriskt |
|---|-----------|---------------|
| Grund | Art. 63.1–63.2, [art. 69](../articles/ammr-069.md). Vid kris [Kris 9.3](../../crisis/articles/crisis-009.md) | Art. 63.3–63.5. Vid kris [Kris 9.1](../../crisis/articles/crisis-009.md) |
| Utlösare | 63.1: utfästelserna är minst 50 % av kommissionens förslag, och UT anmodar. 63.2: IN erbjuder sig (tröskeln nådd, eller IN har utfäst minst 50 % av sin andel som omfördelningar), och UT samtycker | 63.3–63.4: utfästelserna ligger under tröskelvärdena. 63.5: IN har inte genomfört sina utfästa omfördelningar vid årets slut, och UT begär det |
| Hur många | Det antal IN godtar. IN får godta färre än UT anmodat | 63.3–63.4: upp till det högre av tröskelvärdena. 63.5: upp till det utfästa antalet. Aldrig över den rättvisa andelen (63.7). Vid kris upp till 100 % av behoven, också utöver andelen |
| Frist | **30 dagar** för IN att svara (69.2). Ingen följd angiven, tystnad är inte godtagande | 63.5: **så snart som möjligt** efter årets slut. 63.3–63.4: ingen frist |
| Regel | [RULE-AMMR-063-002](../rules/rule-ammr-063-002.md) | [RULE-AMMR-063-001](../rules/rule-ammr-063-001.md), [RULE-CRI-009-001](../../crisis/rules/rule-cri-009-001.md) |

**Gemensamt för båda spåren:**

1. IN identifierar de enskilda ansökningarna, informerar UT via DubliNet och anger sitt ansvar i Eurodac (63.6, 69.3, [Eurodac art. 16.3](../../eurodac/articles/eur-016.md)). Ingen frist anges.
2. Villkoren i 63.8 ska vara uppfyllda. Sökanden är inte ett ensamkommande barn, UT är ansvarig enligt art. 29–33, sökanden har inte avvikit från IN, och personen har inte beviljats skydd eller inresa.
3. **Fristen i art. 39.1 får inte ha löpt ut** (63.8 c). Det är fristen för framställan om övertagande: 2 månader från registreringen, 1 månad vid träff i Eurodac eller VIS, upp till 4 månader vid kris. Texten kallar den "tidsfrist för överföring", vilket är oklart ([Konsekvens vid överskriden frist](../../../shared/time-limits/concepts/konsekvens-vid-overskriden-frist.md)).
4. IN får också ta ansvar för personer vars ansökan avslagits slutligt hos UT (63.9).

**Efter kris:** en stat som tagit ansvar utöver sin rättvisa andel får sätta ned framtida bidrag med motsvarande antal, inom fem år ([Kris 9.4–9.5](../../crisis/articles/crisis-009.md)).

---

## Juridiska milstolpar

- Migration pressure established
- Solidarity pool activated
- Omfördelning bekräftad
- Transfer completed
- Responsibility transferred

---

## Tillståndsförändringar

| Före | Åtgärd | Efter |
|------|--------|-------|
| Sökande i utsatt stat | Omfördelning | Sökande i bidragande stat, ansvar övergått |

---

## Regler

- [RULE-AMMR-057-001](../rules/rule-ammr-057-001.md) — Skyldighet att bidra
- [RULE-AMMR-063-001](../rules/rule-ammr-063-001.md) — Obligatorisk ansvarskompensation
- [RULE-AMMR-063-002](../rules/rule-ammr-063-002.md) — Frivillig ansvarskompensation
- [RULE-AMMR-066-001](../rules/rule-ammr-066-001.md) — Referensnyckel
- [RULE-AMMR-067-001](../rules/rule-ammr-067-001.md) — Förfarande inför omfördelning

---

## Se även

- [Tolkning: hela omfördelningsflödet](../interpretations/relocation-flow.md)
- [Omfördelning UT](relocation-out.md)
- [Omfördelning IN](relocation-in.md)
