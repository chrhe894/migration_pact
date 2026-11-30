---
tags:
  - asylgränsförfarande
  - gränsförfarande
  - process
---


# PROC-BRD-001

# Asylgränsförfarande

## Trigger

Screening avslutad och sökanden uppfyller villkoren för gränsförfarande (artikel 43) eller gränsförfarandet är obligatoriskt (artikel 45).

---

## Resultat

Beslut fattat — beviljande, avslag eller undantag med inresa.

---

## Huvudflöde

<object type="image/svg+xml" data="../diagrams/asylum-border-procedure.svg" width="100%"></object>

Källa: [`asylum-border-procedure.pu`](../diagrams/asylum-border-procedure.pu)

---

## Alternativt flöde — undantag för sårbara och barn (art. 53)

Gränsförfarandet får inte tillämpas, eller ska upphöra, i varje skede av förfarandet om ([APR art. 53.2](../articles/apr-053.md), [RULE-APR-053-001](../rules/rule-apr-053-001.md)):

- a) grunderna för att neka prövning eller för påskyndat förfarande inte gäller eller inte längre gäller,
- b) nödvändigt stöd inte kan ges till sökande med **särskilda mottagandebehov**, inbegripet underåriga, på platserna för gränsförfarandet,
- c) nödvändigt stöd inte kan ges till sökande i behov av **särskilda förfarandegarantier** på dessa platser,
- d) det finns relevanta **medicinska skäl**, inklusive psykisk hälsa,
- e) garantierna och förhållandena för förvar i mottagandedirektivet art. 10–13 inte är uppfyllda och förfarandet inte kan genomföras utan förvar.

Då ska sökanden tillåtas resa in och prövas i lämpligt förfarande enligt kapitel III. **Ensamkommande barn** prövas i gränsförfarandet bara om de anses vara en fara för säkerheten eller allmän ordning (art. 53.1 med 42.3 b). Råder tvivel om åldern ska en åldersbedömning göras omgående.

**Effekt på fristen:** tolvveckorsfristen (art. 51.2) slutar gälla. Ordinarie frister i art. 35 gäller i stället. Vid kris gäller även [krisförordningen art. 11.7 och 11.9](../../crisis/articles/crisis-011.md), se [PROC-CRI-001](../../crisis/processes/activate-crisis-measures.md).

> **Ändrat innehåll (2026-09):** flödet räknade tidigare inte upp alla fem grunderna. Grund a och e saknades, och grund d beskrevs som "behöver medicinsk vård" i stället för medicinska skäl.

---

## Alternativt flöde — kapacitet uppnådd

Om statens kapacitet uppnåtts: obligatorisk tillämpning av vissa grunder upphör, reguljärt förfarande tar vid.

---

## Alternativt flöde — 12 veckor passerar utan beslut

Sökanden tillåts resa in, utom när gränsförfarandet för återvändande enligt förordning 2024/1349 art. 4 är tillämpligt ([APR art. 51.2](../articles/apr-051.md)). Ärendet övergår till reguljärt förfarande.

> **Rättelse (2026-09):** undantaget för gränsförfarandet för återvändande saknades.

---

## Juridiska milstolpar

- Application registered
- Border procedure initiated (ingen inresa)
- Application lodged (5 dagar)
- Decision (inom 12 veckor)
- Entry permitted / Återvändande vid gräns initiated

---

## Tillståndsförändringar

| Före | Åtgärd | Efter |
|------|--------|-------|
| Sökande efter screening, vid gränsen | Gränsförfarande (12 veckor) | Beviljat: inresa / Avslag: återvändandeförfarande vid gräns |

---

## Tidsfrister

| Tidsfrist | Källa | Kommentar |
|-----------|-------|-----------|
| **Gränsförfarande** — 12 veckor | [APR art. 51](../articles/apr-051.md) | Maximal varaktighet |
| **Inlämnande** — 5 dagar | [APR art. 51](../articles/apr-051.md) | Från registrering till inlämnande |
| **Vid kris** — 18 veckor | [Krishanteringsförordningen art. 11](../../crisis/articles/crisis-011.md) | Förlängd tidsfrist vid kris |

### Koppling till statistik

| Datapunkt | Betydelse | Källa |
|-----------|-----------|-------|
| Bifallsandel <20% | Obligatoriskt gränsförfarande om nationell bifallsandel under 20% | [APR art. 45](../articles/apr-045.md) |
| Kapacitetsberäkning | Avgör om obligatorisk tillämpning upphör | [APR art. 47](../articles/apr-047.md) |
| Antal gränsförfaranden | Uppföljning av volymer | Nationell statistik |

---

## Regler

- [RULE-APR-043-001](../rules/rule-apr-043-001.md) — Villkor för tillämpning
- [RULE-APR-043-002](../rules/rule-apr-043-002.md) — Inresa nekas
- [RULE-APR-045-001](../rules/rule-apr-045-001.md) — Obligatorisk tillämpning
- [RULE-APR-051-001](../rules/rule-apr-051-001.md) — Inlämnande inom 5 dagar
- [RULE-APR-051-002](../rules/rule-apr-051-002.md) — Maximal varaktighet 12 veckor
- [RULE-APR-053-001](../rules/rule-apr-053-001.md) — Undantag för sårbara

---

## Delade aktiviteter

- [Verifiera identitet](../../../shared/identity/activities/verify-identity.md)
- [Fastställ tolkbehov](../../../shared/interpreters/activities/determine-interpreter-needs.md)

---

## Diagram

Se huvudflöde ovan.
