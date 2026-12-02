---
tags:
  - pröva-en-ansökan
  - asylförfarande
  - process
---


# PROC-ASY-001

# Pröva en ansökan

## Trigger

En ansökan om internationellt skydd har lämnats in och den ansvariga medlemsstaten ska pröva den.

---

## Resultat

Ett beslut har fattats om ansökan — beviljande av skydd, avslag eller konstaterat återkallande.

---

## Huvudflöde

<object type="image/svg+xml" data="../diagrams/examine-an-application.svg" width="100%"></object>

Källa: [`examine-an-application.pu`](../diagrams/examine-an-application.pu)

---

## Alternativt flöde — påskyndat förfarande

Om grunder enligt artikel 42 föreligger ska förfarandet påskyndas ([RULE-APR-042-001](../rules/rule-apr-042-001.md)). Beslut ska fattas inom tre månader ([RULE-APR-042-002](../rules/rule-apr-042-002.md)).

---

## Alternativt flöde — särskilda förfarandegarantier
Bedömningen av om sökanden behöver särskilda förfarandegarantier ska vara klar inom **30 dagar** ([APR art. 20.3](../../../shared/vulnerable-persons/articles/apr-020.md)). Om sökanden behöver stöd som inte kan ges i det påskyndade förfarandet ska myndigheten **inte tillämpa eller avbryta** det ([APR art. 21.2](../../../shared/vulnerable-persons/articles/apr-021.md)). Särskild uppmärksamhet ska ägnas åt personer som utsatts för tortyr, våldtäkt eller andra allvarliga former av våld.

**Effekt på fristen:** prövningen fortsätter som ordinarie prövning i sak. Fristen på 3 månader (art. 35.3) ersätts av 6 månader, som kan förlängas med 6 (art. 35.4–35.5). Förordningen säger inte uttryckligen från vilken dag 6 månader räknas vid bytet. Art. 42.2, som gäller byte på grund av komplexitet, hänvisar till art. 35.4, och den fristen räknas från inlämnandet.

---
## Alternativt flöde — underåriga i påskyndat förfarande
Påskyndat förfarande får tillämpas på underåriga bara på de grunder som anges i [APR art. 42.3](../articles/apr-042.md), bland annat säkert ursprungsland, fara för säkerheten och efterföljande ansökan som inte avvisas. Övriga grunder i art. 42.1 gäller inte för underåriga.

---
## Alternativt flöde — prioritet
Prövningen **får** prioriteras för sökande med särskilda mottagandebehov eller behov av särskilda förfarandegarantier, särskilt ensamkommande barn ([APR art. 34.5 b](../articles/apr-034.md)). Vid kris **ska** den prioriteras (krisförordningen art. 11.5). Prioritet ändrar inte fristerna. Se [Prioritet i handläggningen](../../../shared/priority/README.md).

---
## Alternativt flöde — uttryckligt återkallande

Om sökanden uttryckligen återkallar sin ansökan avbryts prövningen och ett beslut fattas om att ansökan är uttryckligen återkallad.

---

## Alternativt flöde — implicit återkallande

Om sökanden avviker, inte samarbetar eller inte inställer sig till intervju utan giltigt skäl, kan ansökan betraktas som implicit återkallad efter rimliga ansträngningar att kontakta sökanden.

---

## Juridiska milstolpar

- Application lodged (startpunkt)
- Admissibility decision
- Personal interview conducted
- Decision on the merits

---

## Tillståndsförändringar

| Före | Åtgärd | Efter |
|------|--------|-------|
| Ansökan inlämnad | Admissibility-prövning | Ansökan tillåtlig eller otillåtlig |
| Ansökan tillåtlig | Prövning i sak | Beslut (beviljat/avslag) |

---

## Tidsfrister

| Tidsfrist | Källa | Kommentar |
|-----------|-------|-----------|
| **Reguljär prövning** — 6 månader | [APR art. 35](../articles/apr-035.md) | Från inlämnande till beslut |
| **Påskyndat förfarande** — 3 månader | [APR art. 42](../articles/apr-042.md) | Om grunder enligt art. 42 föreligger |
| **Förlängd prövning** — högst 12 månader (6 + 6) | [APR art. 35.5](../articles/apr-035.md) | Förlängning med högst sex månader, en gång. Tre grunder: oproportionellt många ansökningar, komplexa omständigheter, eller försening som enbart beror på sökanden |
| **Uppskjuten prövning** — högst 21 månader | [APR art. 35.7](../articles/apr-035.md) | Bara vid tillfälligt osäkra förhållanden i ursprungslandet. Översyn minst var fjärde månad. Räknas från inlämnandet |
| **Upptagandeprövning** — 2 månader (+2) | [APR art. 35.1–35.2](../articles/apr-035.md) | Samma tre förlängningsgrunder. 10 arbetsdagar vid art. 38.1 e |

> **Ändrat innehåll (2026-09):** raden "Vid komplexitet" angav bara en av tre förlängningsgrunder, och 21 månader och upptagandeprövningen saknades.

### Koppling till statistik

| Datapunkt | Betydelse | Källa |
|-----------|-----------|-------|
| Bifallsandel | Underlag för att bedöma om påskyndat förfarande kan tillämpas | EUAA kvartalsdata |
| Handläggningstid | Effektivitetsmått mot 6-månaderskravet | Nationell statistik |
| Andel påskyndade | Andel ärenden i påskyndat förfarande | Nationell statistik |

---

## Regler

- [RULE-APR-034-001](../rules/rule-apr-034-001.md) — Individuell, objektiv, opartisk prövning
- [RULE-APR-034-002](../rules/rule-apr-034-002.md) — Prövning mot flyktingstatus och subsidiärt skydd
- [RULE-APR-035-001](../rules/rule-apr-035-001.md) — Tidsfrist sex månader
- [RULE-APR-035-002](../rules/rule-apr-035-002.md) — Förlängning av sakfristen (max 12 månader)
- [RULE-APR-038-001](../rules/rule-apr-038-001.md) — Grunder för avvisning
- [RULE-APR-042-001](../rules/rule-apr-042-001.md) — Grunder för påskyndat förfarande
- [RULE-APR-042-002](../rules/rule-apr-042-002.md) — Tidsfrist tre månader (påskyndat)

---

## Delade aktiviteter

- [Verifiera identitet](../../../shared/identity/activities/verify-identity.md)
- [Fastställ tolkbehov](../../../shared/interpreters/activities/determine-interpreter-needs.md)

---

## Diagram

Se huvudflöde ovan.
