---
name: boxel-ontology
description: 'Use to check the model of a Boxel card or app: which things are cards, how they link, what changes them, and who may. Read it at two moments: when creating a card or an app, after listing its parts and before writing `.gts`; and when reviewing one that is built, including the cards in a listing. Activates on "review the model", "is this modelled right", "how should I model this", "what are the card types", "ontology". Finding existing parts is `catalog-reuse`; how it looks is `design-review`.'
boxel:
  kind: skill
---

# Boxel ontology

Whether an app is made of the right things. Other skills own the steps around it:

- [`catalog-reuse`](../catalog-reuse/SKILL.md) step 1 lists the things and searches for each.
- [`boxel`](../boxel/SKILL.md) → *Decision Trees* says which kind each one is.

## When creating

Take the list from `catalog-reuse` step 1 and ask four things of each card on it. Settle the answers before writing `.gts`: each one is expensive to change once cards hold data.

1. **Does it move through steps?** A step that approves, pays, publishes or messages someone is an operation, not a field edit ([`card-operations-authoring`](../card-operations-authoring/SKILL.md)).
2. **Who may change it?** Anything narrower than "everyone who can write here" is a grant. Hiding a button is not a rule ([`realm-policy-authoring`](../realm-policy-authoring/SKILL.md)).
3. **Do three or more cards share the same fields?** They extend one base card.
4. **Is any fact kept twice?** One card owns it. The others link to it or compute it.

## When reviewing

List the built cards, their fields and their links. Search the catalog for each thing as `catalog-reuse` does. Report each fault by name, with the card and field it is on:

| Fault | Means |
|---|---|
| **Kept as text** | a person, link, date, amount, status, picture or list sits in a plain text or number field |
| **Reinvented** | the base realm or the catalog already has it; show the search result, or it is a guess |
| **Repeated shape** | several cards repeat the same fields, or two cards model one thing |
| **Copy** | one fact is saved in two places, or a hand-kept list stands in for a query |
| **Untyped link** | a link accepts any card but always holds one type |
| **Loose step** | a step that approves, pays, publishes or messages is a plain field edit |
| **Rule in a template** | only the screen stops the action |

Report only. Change nothing unless asked.
