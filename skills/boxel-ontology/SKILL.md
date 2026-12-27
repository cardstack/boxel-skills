---
name: boxel-ontology
description: 'Use before the first search or the first line of `.gts` for anything with more than one kind of thing in it (an app, a card family, a listing), and when reviewing the model of one that is built. Lists the things the app is made of, names the kind of each (card, compound field, typed value, file, link, set, operation, command), and hands each row to the skill that finds or writes it: `catalog-reuse` for cards, fields and commands, `boxel-ui-component-discovery` for template UI. Also names the modelling faults a review reports. Activates on "ontology", "model this domain", "how should I model this", "what are the card types", "card or field", "what should this be", "review the model", and "what is this listing made of".'
boxel:
  kind: skill
---

# Boxel ontology

An app's ontology is the list of things it is made of: what exists, how the things link, what can change them, and who may. Write that list before anything else. Most reinvented types come from skipping it: a builder types `customerName` as text without ever asking whether a customer is a thing.

This skill owns the list and the names of the faults. It does not own the rules for each kind, or the searches. Those stay where they are:

| Question | Owner |
|---|---|
| Which kind is this value? | [`boxel`](../boxel/SKILL.md) → *Decision Trees* |
| Which base field has this shape? | [`boxel/references/base-field-catalog.md`](../boxel/references/base-field-catalog.md) |
| Does a card, field or command for it already exist? | [`catalog-reuse`](../catalog-reuse/SKILL.md) |
| Does a component for it already exist? | [`boxel-ui-component-discovery`](../boxel-ui-component-discovery/SKILL.md) |
| What does a term mean? | [`glossary.md`](../glossary.md) |

## 1. Write the model table

One row for each thing the brief names or implies. A noun is a thing even when the brief reaches it only through an attribute: "the supplier's payment terms" names a supplier.

| Thing | Kind | Search as | Found | Links to |
|---|---|---|---|---|
| Customer | card | `card` Spec | a catalog contact card | Quote (many) |
| Price | typed value | base field catalog | `AmountWithCurrency` | |
| Approve a quote | operation | `command` Spec, then write it | gap | Quote |

- **Thing:** the brief's own word.
- **Kind:** one of the kinds in section 2.
- **Search as:** where that kind is looked up (section 2).
- **Found:** what the search returned, or "gap" once `catalog-reuse` says it is one. Leave it empty until the search has run. Never fill it from memory.
- **Links to:** the other rows this one points at, and whether one or many.

The table is the input to `catalog-reuse` step 1 (*Enumerate*): each row whose kind is a card, a compound field or a command is one need to search for. Every control the screens need (a button, a status pill, a table) goes to `boxel-ui-component-discovery` the same way. Run those searches before writing any `.gts`; this table does not replace them.

Keep the table. When the build is done, each row names what was reused and what was written, which is the proof `catalog-reuse` asks for at the end.

## 2. The kinds

Decide the kind with `boxel`'s *Decision Trees*. This table only says where each kind goes next.

| Kind | It is | Look it up |
|---|---|---|
| **Card** | a thing with its own identity, found or linked to by itself | `catalog-reuse`, `specType: 'card'` |
| **Compound field** | a group of values that only means something inside its owner | `catalog-reuse`, `specType: 'field'` |
| **Typed value** | a date, time, money amount, email, phone, address, colour, or a choice from a fixed list | the base field catalog, then `catalog-reuse`, `specType: 'field'` |
| **File** | a picture, video, document or data file | [`boxel-file-def`](../boxel-file-def/SKILL.md) |
| **Link** | one thing pointing at another | `boxel` → *Decision Trees*; [`query-backed-relationships`](../query-backed-relationships/SKILL.md) for the way back |
| **Set** | "every X that matches" | a query; no field holds it |
| **Derived value** | something worked out from other fields | a `computeVia` formula ([`bxl-authoring`](../bxl-authoring/SKILL.md)) |
| **Operation** | a named change to one card, with a rule about who may make it | [`card-operations-authoring`](../card-operations-authoring/SKILL.md); the rule is a grant ([`realm-policy-authoring`](../realm-policy-authoring/SKILL.md)) |
| **Command** | work across several cards or outside Boxel | `catalog-reuse`, `specType: 'command'`; then [`boxel/references/command-development.md`](../boxel/references/command-development.md) |
| **Control or display** | anything drawn in a template | `boxel-ui-component-discovery` |

Three questions the decision trees do not ask. Answer them for every card row:

1. **Does it have a life?** If the card moves through named steps (draft, submitted, approved), list the steps. A step that moves money, approves, publishes or messages a person is an operation with a grant. A step that is only a label can stay a field edit.
2. **Who may change it?** If the answer is anything other than "every writer of the realm", a grant holds the rule. A button a template hides is not a rule.
3. **Do several rows share a shape?** If three or more cards carry the same fields (seven kinds of question, seven kinds of answer), they extend one base card.

## 3. Things builders type as text

A review of seven catalog submissions found the same things kept as plain text or a bare number again and again. When the brief contains one, it is a row in the table and a search, not a `StringField`:

- a person, a customer, a contact, an employee, a respondent
- a price, a total, a currency
- a status, a stage, a kind, a mode
- a date, a time, a start and an end
- a picture, a video, an attachment
- a phone number, an email, an address, a place
- a line item, a product, a quote, an invoice
- a survey, a question, an answer, a choice
- an approval, a consent
- which AI model to use
- a list of records packed into one text area

These are search terms. What each search returns changes as the catalog grows, so nothing here names the type to use.

## 4. Faults a model review reports

Use these names when reviewing a model, so every review says the same thing. Each fault's fix belongs to the owner named.

| Fault | Means | Fix owned by |
|---|---|---|
| **Thing kept as text** | a field holds the name of something that is, or should be, a card | `catalog-reuse`, then `boxel` |
| **Link kept as text** | an id, address or name sits where a link belongs | `boxel` → *Decision Trees* |
| **Typed value kept as text** | a date, money amount, phone, email, picture or status sits in a plain text or number field | base field catalog; `boxel/references/enumerations.md` |
| **Structure kept as text** | a list or record is packed into one text area | `boxel` → *Decision Trees* |
| **Reinvented** | the base realm or the catalog already has it | `catalog-reuse` |
| **Repeated shape** | several cards repeat the same fields with no base card | `boxel` |
| **Two types, one concept** | two cards model the same thing | keep one |
| **Copy** | one fact is saved in two places and can drift | one owner; the other computes or links |
| **Hand-kept set** | a `linksToMany` stands in for "everything that matches" | a query |
| **Untyped link** | a link points at any card when it always holds one type | name the type |
| **Loose step** | a step that moves money, approves, publishes or messages is a plain field edit | `card-operations-authoring` |
| **Rule in a template** | only the screen stops the action | `realm-policy-authoring` |

Report a fault with the row it is on and the search that shows what to reuse. "Reinvented" without a search result is a guess.

## Related

- [`catalog-reuse`](../catalog-reuse/SKILL.md) — runs the searches for the card, field and command rows.
- [`boxel-ui-component-discovery`](../boxel-ui-component-discovery/SKILL.md) — runs the searches for controls and displays.
- [`domain-interview`](../domain-interview/SKILL.md) — when the things are not yet known, it finds them by asking; its brief's schema is this table's source.
- [`boxel`](../boxel/SKILL.md) — the rules for each kind.
