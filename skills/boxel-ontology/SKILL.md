---
name: boxel-ontology
description: 'Use at two moments: before creating a card or an app, to list the things it is made of so each one is searched for before it is written; and when reviewing a card, an app or a listing, to name what is wrong with its model. Activates on "create a card", "build an app", "model this domain", "card or field", "what should this be", "ontology", "review the model", and "what is this listing made of".'
boxel:
  kind: skill
---

# Boxel ontology

List the things an app is made of before typing any field. A builder who types `customerName` as text never searches for a customer, so never finds the contact card that already exists.

This skill only makes the list. The index of what already exists is the catalog's Specs, and the skills below search it.

## Creating a card

Write one row for each thing the request names or implies. "The supplier's payment terms" names a supplier. A single card usually needs two or three rows.

| Thing | Kind | Found |
|---|---|---|
| Customer | card | |
| Price | typed value | |
| Approve a quote | operation | |
| Status pill | display | |

Decide the kind with [`boxel`](../boxel/SKILL.md) → *Decision Trees*. The kind says where to look:

| Kind | Look in |
|---|---|
| Card, compound field, command | [`catalog-reuse`](../catalog-reuse/SKILL.md) |
| Typed value (date, money, email, phone, address, status) | [base field catalog](../boxel/references/base-field-catalog.md), then `catalog-reuse` |
| Picture, video, document | [`boxel-file-def`](../boxel-file-def/SKILL.md) |
| Control or display | [`boxel-ui-component-discovery`](../boxel-ui-component-discovery/SKILL.md) |
| Motion | [`card-motion`](../card-motion/SKILL.md) |
| "Every X that matches" | [`query-backed-relationships`](../query-backed-relationships/SKILL.md) |
| Operation: a named change to one card | [`card-operations-authoring`](../card-operations-authoring/SKILL.md) |

Fill *Found* from the search, never from memory: what you reuse, or "gap".

Then ask three things of each card:

1. **Does it move through steps?** A step that approves, pays, publishes or messages someone is an operation, not a field edit.
2. **Who may change it?** Anything narrower than "everyone who can write here" is a grant ([`realm-policy-authoring`](../realm-policy-authoring/SKILL.md)). Hiding a button is not a rule.
3. **Do three or more cards share the same fields?** They extend one base card.

## Reviewing a model

Write the same table from the built cards, run the searches, and report each fault by name with the row it is on:

| Fault | Means |
|---|---|
| **Kept as text** | a person, link, date, amount, status, picture or list sits in a plain text or number field |
| **Reinvented** | the base realm or the catalog already has it; show the search result, or it is a guess |
| **Repeated shape** | several cards repeat the same fields, or two cards model one thing |
| **Copy** | one fact is saved in two places and can drift, or a hand-kept list stands in for a query |
| **Untyped link** | a link accepts any card but always holds one type |
| **Loose step** | a step that approves, pays, publishes or messages is a plain field edit |
| **Rule in a template** | only the screen stops the action |

## Related

- [`domain-interview`](../domain-interview/SKILL.md) finds the things by asking, when the request does not name them.
