---
name: boxel-ontology
description: 'Use to map what a Boxel card or app is made of: its objects (cards), the links between them, and the actions on them (operations and commands). Read it at two moments: when creating a card or an app, before writing `.gts`; and when reviewing one that is built, including the cards in a listing. Activates on "ontology", "map this app", "what are the card types", "how do the cards link", "how should I model this", "review the model". Finding parts that already exist is `catalog-reuse`; how it looks is `design-review`.'
boxel:
  kind: skill
---

# Boxel ontology

An app's ontology is three things:

- **Objects:** the things it is about. In Boxel, cards.
- **Links:** how the objects connect. `linksTo`, `linksToMany`, or a query.
- **Actions:** what can be done, and by whom. Two kinds:
  - An **operation** is a named change to a card that the realm carries out. A grant in the realm's policy says who may.
  - A **command** (also called a tool) is code: work that needs an AI model, the app's own services, or logic around a fetch.

[`catalog-reuse`](../catalog-reuse/SKILL.md) answers a different question: whether an object or a command already exists. [`boxel`](../boxel/SKILL.md) → *Decision Trees* says whether a value is an object or only a field.

## The map

One row for each object:

| Object | Links to | Lifecycle | Actions |
|---|---|---|---|
| Quote | Customer (one), Line Item (many) | draft → sent → approved or declined | operations: send, approve and decline (only a manager) · command: draft with AI |
| Customer | | none | |

The **lifecycle** is the steps an object moves through, in order. Write "none" when it has none. Each arrow is an action. When a button only edits fields from the screen, write "screen only": it is neither an operation nor a command.

The map also shows where motion can help: a lifecycle step, or a link someone opens, is a change on screen. Which motion, and which existing demo to start from, is [`card-motion`](../card-motion/SKILL.md).

**When creating,** start from the list `catalog-reuse` step 1 makes, and fill the map before writing `.gts`. Links and actions are expensive to change once cards hold data.

**When reviewing,** read the map from the built cards, then report the faults below.

## Check the map

| Part | Ask | Fault to report |
|---|---|---|
| Objects | Is a person, date, amount, status, picture or list sitting in a plain text or number field, and does something depend on it? A name that is only shown can stay text. | **Kept as text** |
| Objects, actions | Does the base realm or the catalog already have this card, field or command? Show the search result. | **Reinvented** |
| Objects | Do three or more cards repeat the same fields, or two cards model one thing? | **Repeated shape** |
| Links | Is an id or a name typed where a link belongs? | **Kept as text** |
| Links | Does a link accept any card but always hold one type? | **Untyped link** |
| Links | Is one fact saved in two places, or a list kept by hand where a query would do? A value frozen on purpose, such as an approved total, is not a copy. | **Copy** |
| Actions | Is a step that approves, pays, publishes, messages or decides a result a plain field edit? | **Loose step** ([`card-operations-authoring`](../card-operations-authoring/SKILL.md)) |
| Lifecycle | Can a card skip a step, or go back when it should not? The operation's `assert` refuses it. | **Open lifecycle** ([`card-operations-authoring`](../card-operations-authoring/SKILL.md)) |
| Actions | Is the screen the only thing stopping someone? Does taking part need write access that also lets them change the result? | **Rule in a template** ([`realm-policy-authoring`](../realm-policy-authoring/SKILL.md)) |

When creating, fix the fault in the map. When reviewing, name it with the card and field it is on and what goes wrong because of it, worst first. Change nothing unless asked.
