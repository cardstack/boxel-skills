---
name: bxl-authoring
description: 'Use when writing or reviewing a BXL expression in a Boxel card — a computeVia built from the bxl`…` tag, bxl(…) or bxl.with({ … }), the fx / jq tags, spreadsheet-formula fields, aggregations over linked or query-backed collections. Covers which tag to reach for, what the derive profile refuses outright, the silent traps (a stream where an aggregate was meant, jq interpolation in a plain string, & on a blank field, dates and "today"), and why an indexed computed can differ from the one the viewer sees. Covers sharing def helpers between modules with bxl.with. Activates on bxl`…`, bxl.with(, expression(, fx`…`, jq`…`, "BXL", "formula field", "computed field with Excel functions", "sum the linked cards".'
boxel:
  kind: skill
---

# Authoring BXL in a card

BXL is the workspace's expression language: readable spreadsheet syntax and Excel
formula libraries on top of a jq engine. In a card it drives `computeVia`, which
takes a BXL formula and never a JavaScript function. The forms a definition may
use, and the reason code for each one it may not, are in
[`card-definition-syntax`](../card-definition-syntax/SKILL.md).

```ts
import { bxl } from '@cardstack/bxl';

export class Claim extends CardDef {
  @field paidAmount = contains(NumberField);
  @field reserveAmount = contains(NumberField);
  @field incurredAmount = contains(NumberField, {
    computeVia: bxl`ROUND((PaidAmount + ReserveAmount) * 100) / 100`,
  });
}
```

Write a readable formula with no options as the tag, `` bxl`…` ``. It builds
the same function as ``bxl(fx`…`)`` and is the form to use for a new field,
even when the card's existing fields still use ``expression(fx`…`)``. The
formula compiles once when the class body runs, then evaluates against the card
instance on each read.

The tag takes no JavaScript `${…}`: write the value into the formula, or read
it from a field. A `${…}` is a type error, and it throws when the class body
runs. Plain jq and `{ as: … }` use the call form, ``bxl(jq`…`)`` or
``bxl(fx`…`, { as: … })``. `expression` and `expr` are older aliases of `bxl`,
and a definition can't use them (`bxl-string-form`). When you edit a card that
does, change ``expression(fx`…`)`` and `expression('…')` to `` bxl`…` ``.

The rest of this skill is the decision layer and the trap list. For the 6
formulas that cover 90% of cards (`cardTitle` with `CardInfo.Name`, `TEXTJOIN`,
sums/counts, `IFS`, safe division, word counts), read
[`references/quick-cookbook.md`](references/quick-cookbook.md). For the full
syntax surface — labels, row selectors, predicates, the Excel function matrix —
read [bxl.boxel.site](https://bxl.boxel.site).

## 1. Which tag

| Source contains                             | Reach for       | Why                                                    |
| ------------------------------------------- | --------------- | ------------------------------------------------------ |
| Readable BXL, no options                    | `` bxl`…` ``    | Same as ``bxl(fx`…`)``, with nothing to wrap           |
| `\(…)` jq interpolation                     | `` jq`…` ``     | A plain string drops the backslash — see trap 4        |
| Excel functions (`ROUND`, `IFS`, `SUM`)     | `` fx`…` ``     | Readable-syntax compilation, explicit at the call site |
| Bare PascalCase field labels (`PaidAmount`) | `` fx`…` ``     | The compiler resolves them to `.paidAmount`            |
| Pure jq (`.claims \| length`)               | `` jq`…` ``     | Skips the readable-syntax compile step                 |

Write a multi-word field in PascalCase, `LineItem`. In quotes, `"Line Item"` is
text and not the field.

Some field names need the dot form, `.end`, because the PascalCase name means
something else. `End`, `Then`, `Else`, `As` and other jq keywords are syntax
errors; `X`, `Q1` and `URL` are read as function calls; `Not` gives `false` with
no error. Write `.end`, `.x`, `.q1`, `.URL` and `.not`.

Always write a tag. A plain string compiles like `` fx`…` ``, but a definition
can't use one (`bxl-string-form`), and it breaks `\(…)`.

Mixing dialects inside one source is fine — `` fx`IF(.status == "Open", 1, 0)` ``
and `` fx`if Status == "Open" then 1 else 0 end` `` both work. Case is the
dispatch: `IF(cond, t, f)` is the Excel function, `if cond then … end` is the jq
construct.

## 2. The `derive` profile — what a computed may not do

A BXL `computeVia` validates against the `derive` profile **when the field is
defined**, so a violation throws while the card module loads rather than
producing a wrong value. The diagnostic names the rule:

```text
computeVia expression violates the derive profile:
derive-call-banned: Profile.derive is for deterministic write/index-time
computation and cannot use call TODAY: volatile calls are not stable write-time
derivations.
```

Refused: volatile calls (`TODAY`, `NOW`, `RAND`, `RANDBETWEEN`, and the two
clock-reading validator helpers `isAfter` / `isBefore`) · request, actor and
mutation context (`@User`, `@Env`, `$new`, `$old`) · recursive `def` helpers ·
jq `try` / `catch` · `error` · `label` / `break` · assignment (`=`, `|=`) ·
recursive descent (`..`) · format filters (`@csv`) · control and side-effect
calls (`debug`, `env`, `input`, `stderr`, `halt`) · runtime metadata
(`builtins`).

Allowed and useful: `IFERROR` / `IFNA` · optional access (`.a?`) · aggregates
(`SUM`, `AVERAGE`, `COUNT`, `NPV`) · validator helpers (`isEmail`, `isDate`) ·
`LET` · bindings (`. as $x | …`) · explicit folds (`reduce`, `foreach`) ·
non-recursive `def` helpers · structural ops (`keys`, `to_entries`, `group_by`,
`unique`, `tojson`).

`isAfter` and `isBefore` are the surprise on that list: they sit among the
validator helpers, they look like ordinary date comparisons, and they default
their second argument to the current time — so the profile classes them with
`NOW`. Compare the `tojson` text of two stored dates instead; the operators
don't work on dates themselves (§9).

A helper may call other helpers —
`` jq`def lineTotal: .quantity * .unitPrice; def taxed: lineTotal * 1.2; .lineItems | map(taxed)` ``
— and its body follows every rule above, so
`` jq`def stamp: NOW(); stamp` `` is refused the same way `NOW()` is. A helper
that calls itself, directly or through another helper, is refused with
`derive-def-recursive`. Write the loop with `reduce` or `foreach` over an array
or over `range` instead: a factorial is
`` jq`reduce range(1; .n + 1) as $i (1; . * $i)` ``.

A helper's parameters belong to the helper. Inside its body, a parameter named
like one of the card's fields is the argument, never the field, so name
parameters for what they mean without checking the card's labels. In
`` fx`def netOf(Subtotal): Subtotal - Subtotal * DiscountPercent / 100; netOf(50)` ``
the body's `Subtotal` is `50`, even on a card with a Subtotal field, while
`DiscountPercent`, which isn't a parameter, reads the card as usual. Spell the
parameter in the body exactly as the parameter list declares it: with a
parameter `subtotal`, a body that writes `Subtotal` reads the field.

### Sharing a helper between cards

A helper several cards need lives in its own module, as an exported `fx` or
`jq` literal that holds one `def`, exported under the def's name. A formula
that calls it passes it with `bxl.with({ … })`, which returns the same tag and
call with those helpers in scope:

```ts
// money.gts
import { fx } from '@cardstack/bxl';
export const netOf = fx`def netOf(amount; pct): amount - amount * pct / 100;`;
export const clampMin = fx`def clampMin(val; floor): IF(val < floor, floor, val);`;

// invoice.gts
import { bxl, jq } from '@cardstack/bxl';
import { clampMin, netOf } from './money';

@field total = contains(NumberField, {
  computeVia: bxl.with({ netOf })`netOf(Subtotal; DiscountPercent)`,
});
@field flooredTotal = contains(NumberField, {
  computeVia: bxl.with({ clampMin, netOf })`clampMin(netOf(Subtotal; DiscountPercent); 0)`,
});
@field badge = contains(BadgeField, {
  computeVia: bxl.with({ netOf })(
    jq`{ label: (if netOf(.subtotal; .discountPercent) > 1000 then "Large" else "Standard" end) }`,
    { as: BadgeField },
  ),
});
```

- **Only the helpers passed to `with` are in scope.** A call to any other name
  that isn't a builtin throws when the card module loads. A helper that calls
  another helper reaches it only when the formula passes both, so pass every
  helper the formula reaches, not just the one it calls.
- **Each key is the helper's `def` name.** `bxl.with({ net: netOf })` throws;
  a namespace import is passed under the def name,
  `bxl.with({ netOf: money.netOf })`. Inside a formula, `money.netOf` is a
  field path, never a helper.
- **Don't name a helper after an Excel function.** `sum`, `round`, `value`
  and the like reach the builtin from a readable formula, so `bxl.with`
  refuses them; call it `lineSum` or `roundTo`.
- **Separate parameters with `;`.** A helper is a jq `def`, so
  `netOf(Subtotal; DiscountPercent)`, not `netOf(Subtotal, DiscountPercent)`.
- **The `derive` rules cover every helper.** A banned call inside an imported
  helper is refused like one in the formula, and so are two helpers in
  different modules that call each other.
- **Parameters shadow builtins too,** so `floor` above is the argument, not
  the `floor` function. A parameter spelled like a call `derive` refuses,
  such as `now`, is refused like the call.

`bxl.with` takes only helpers: a string or a compute function there is a type
error. Write a helper used by one card inline in its formula instead.

The boundary is determinism: a derived value comes from the record snapshot, not
from the clock, the viewer, or the request. It is computed once server-side and
stored in the search doc, so anything ambient would bake one viewer's answer in
for everyone.

## 3. An aggregate needs a collected array, not a stream

**The single most expensive trap.** jq function arguments are streams, so
navigating into an array field and handing that straight to an aggregate calls
the aggregate once *per element* — and the field receives an array of per-element
results instead of one number. Nothing errors.

```ts
// WRONG — compiles to SUM(.claims[].paid); with two claims the field gets [10, 5]
computeVia: bxl`SUM(Claims[].Paid)`;

// RIGHT — collect first, then aggregate: 15
computeVia: bxl`SUM([Claims[].Paid])`;

// RIGHT — the jq spelling, with a fallback for the empty case
computeVia: bxl(jq`[.claims[] | .paidAmount] | add // 0`);
```

Same for `AVERAGE`, `COUNT`, `MAX`, `MIN`, `SUMIF`. Collect **the argument that
iterates**, and only that one — the rule is narrower than "wrap everything", and
wrapping the wrong thing is its own bug:

- An iterating path is what needs it: `SUM([Claims[].Paid])`,
  `SUMIF([Claims[].Paid], ">6")`.
- A field that already holds an array is a single value. `SUM(Amounts)` over a
  `containsMany(NumberField)` is correct as it stands.
- A comma list is collected by the compiler, which is why the multi-argument
  spelling has never shown the trap: `SUM(Paid, Reserve)` compiles to
  `SUM([.paid, .reserve])`, and even `SUM(Claims[].Paid, 0)` becomes
  `SUM([.claims[].paid, 0])`. Write the `[…]` anyway — the single-argument form
  is what an author reaches for next.
- **Never wrap a scalar parameter.** `ROUND([1.234], 2)` and
  `NPV([0.1], CashFlows)` hand an array to a function that wants a number; each
  returns null.

A bare PascalCase label resolves to a single camelCase path segment. A quoted
multi-word label is text, and a path through one fails loudly (`Cannot index
string with string`). The `schema` option that changes both is rejected in a
definition (`bxl-options`).

Check the compiled jq when in doubt — the factory exposes it:

```ts
bxl`SUM([Claims[].Paid])`.bxl;
// { source, compiledSource: 'SUM([.claims[].paid])', warnings, deps, memoize }
```

## 4. `\(…)` in a plain string is silently inert

A JS string literal and an untagged template both drop the backslash before `(`,
so the runtime never sees the interpolation and the field renders the literal
text `(.bpSystolic)/(.bpDiastolic)`. No lint pass in a realm flags this.

```ts
// WRONG — yields "(.bpSystolic)/(.bpDiastolic)"
computeVia: bxl('"\(.bpSystolic)/\(.bpDiastolic)"');

// RIGHT — the tag passes the raw source through
computeVia: bxl(jq`"\(.bpSystolic)/\(.bpDiastolic)"`);
```

Either tag preserves it — both read the raw strings, so `` fx`"\(.bpSystolic)"` ``
interpolates too. The plain string is the one broken form.

Inside `\(…)` you are in jq, and the readable-syntax pass does not reach in:
a PascalCase label there is read as a function call, and
`` fx`"\(PaidAmount) paid"` `` throws `'PaidAmount/0' is not defined` the first
time the field is read. Write the path — `` fx`"\(.paidAmount) paid"` ``.

## 5. Blank inputs: what propagates, what absorbs

Missing and null operands are tolerated rather than fatal, which means a wrong
answer is quiet. The model, for a card whose numeric fields are unset:

| Expression                            | Result  | Reason                                      |
| ------------------------------------- | ------- | ------------------------------------------- |
| `` fx`Paid + Reserve` ``              | `null`  | null propagates through arithmetic          |
| `` fx`Paid + 5` ``                    | `5`     | a null addend contributes nothing           |
| `` fx`SUM(Paid, Reserve)` ``          | `0`     | aggregates skip blanks, Excel-style         |
| `` fx`ROUND(Paid + Reserve)` ``       | `0`     | `ROUND` absorbs a null operand              |
| `` fx`Premium / 0` ``                 | `null`  | division by zero yields null, not `#DIV/0!` |
| `` jq`[.claims[] \| .paid] \| add` `` | `null`  | `add` over an empty array is null           |
| `` jq`.name \| startswith("a")` ``    | `false` | string predicates on null are false         |

Guard with `//`, the jq alternative operator: `(Paid // 0) + (Reserve // 0)`,
`add // 0`. Because division by zero produces null rather than an error,
`IFERROR` does **not** rescue it — guard the divisor instead.

**`&` renders a blank operand as the text `null`.** `` fx`Name & " (" & Tier &
")"` `` on a card with no tier yields `Acme (null)`. Write
`` fx`Name & " (" & (Tier // "") & ")"` ``, or use `CONCAT` / `TEXTJOIN`, which
drop blanks.

## 6. Excel error sentinels blank the field; other failures fail the card

Sentinels (`#N/A`, `#DIV/0!`, `#VALUE!`, `#REF!`, `#NUM!`) are raised as values
inside evaluation and caught at the factory boundary, which returns `null`. That
much is safe: `` fx`INDEX(Rows, 99)` `` leaves one blank field rather than
failing the card.

A sentinel blanks the **whole** expression, not the sub-call that raised it — it
propagates out through every enclosing call until the boundary catches it.
`` fx`ROUND(NA()) + 5` `` is null, not 5, even though `ROUND` absorbs a null
operand. Catch it where you want the fallback:
`` fx`IFERROR(VLOOKUP(Sku, Rows, 2, FALSE), "unlisted")` ``,
`` fx`IFNA(NA(), "none")` ``. An `AVERAGE` over an empty collection raises
`#DIV/0!` and therefore lands as null.

Anything that is **not** a sentinel does fail the card. A misspelled function
name compiles happily and throws on the first read — `` fx`SUMM([Amounts])` ``
gives `'SUMM/1' is not defined` — and so does a structural operation applied to
the wrong shape (`` jq`unique` `` over an object rather than an array). Those
surface as an indexing error on the instance, not as a blank field, so a typo in
a formula is a broken card and not a quiet null.

## 7. Linked cards, query-backed inverses, and staleness

Paths traverse links, including several hops: `` jq`.policy.customer.name` ``
reads across two `linksTo` edges, and a missing hop anywhere yields null.

A query-backed `linksToMany` — the inverse side, derived from a filter rather
than stored on the card — behaves differently from a stored link, and this is
the part worth understanding before you aggregate over one:

- It resolves against the **live index at visit time**. On a realm's first index
  pass the index is still empty, so aggregates over the inverse bake in their
  empty-set values; the next visit of the aggregating card converges them.
- Only stored edges drive invalidation. Writing a `Claim` reindexes that claim;
  the `Policy` whose inverse contains it keeps the aggregate from its last visit
  until something revisits the policy. Aggregates over an inverse are eventually
  consistent by design.
- The browser resolves the inverse live during render, so the number a viewer
  sees can be the converged one while the indexed value — the one search filters
  and sorts on — is still from the last visit.
- It resolves a **bounded page** of its query, not the whole match set — 500
  rows by default. An aggregate over an inverse with more matches than that
  reduces over the first page and reports a confidently wrong number, with
  nothing in the card to say so. `Claims | length` over 600 claims is 500.

Guidance: aggregate over query-backed inverses for display and reporting; do not
treat such a field as a promptly-correct index-time fact, and do not build a
filter or sort that depends on it being current. Before reducing over one,
check the match count against the rows in hand:
`getRelationshipMembershipState(this, 'claims')` reports `totalMatchCount` and
`isPartial`. It is JavaScript, so call it from a getter; a formula can't. A
**count-shaped** rollup should read `totalMatchCount` rather than aggregate at
all, which sidesteps the page ceiling entirely; where the rows themselves are
needed, the field must declare a page big enough to hold them —
see [`query-backed-relationships`](../query-backed-relationships/SKILL.md).
When the aggregate must be index-accurate, put the edge on the aggregating card
(a stored `linksToMany`) so a write to either side invalidates it. Where you accept the lag, say so in a
comment at the field — the indexed value is server-computed and may differ from
the one on screen, and the next reader has no other way to tell that was a
choice.

## 8. Cyclic card graphs are safe but clipped

Card graphs are legitimately cyclic (a claim links to its policy, the policy's
inverse contains the claim); jq's data model is not. Re-entering a card already
on the traversal path yields a bounded `{ id }` reference — the same clip a
search doc applies — so `` jq`[.claims[] | .policy.id]` `` reads one id per
claim, and the policy's other fields read null from that direction. Structural operations
(`unique`, `tojson`, `==`) terminate and stay field-aware, comparing cards by
their materialized values.

Two consequences for data modeling:

- Read a value from the near side of a cycle, not by walking back across it. A
  claim reaching `.policy.annualPremium` is fine; a policy reaching
  `.claims[].policy.annualPremium` gets null.
- A computed whose program reads the **values** of its own card — `tojson`,
  `to_entries`, `. == .` over `.` — re-enters the field it is producing. That
  in-flight read is blank, the spreadsheet circular-reference surface, so
  `` jq`tojson` `` on a card yields `{"a":1,"derived":null}` rather than
  recursing. `` jq`keys` `` is safe for the opposite reason: it reads the field
  names, never their values, so nothing re-enters. `` jq`unique` `` over `.`
  is not a self-reference problem at all — it throws, because `unique` wants an
  array and a card is an object.

## 9. Dates: convert the field first, and "today" is not available

A `DateField` or `DateTimeField` reaches a formula as a JavaScript `Date`, which
most of the language doesn't accept. Nothing warns you about the first three:

| On two date fields that are set | Result |
| --- | --- |
| `StartDate < EndDate`, `StartDate > EndDate` | always `false` |
| `StartDate = EndDate` | always `true` |
| `DAYS(EndDate, StartDate)`, `EDATE(StartDate, 1)` | `null` |
| `EndDate - StartDate` | throws, and the card fails to index |

Convert each date first, and check that both are set:

```ts
// Which is later
computeVia: bxl`.startDate != null and .endDate != null and (.startDate | tojson) < (.endDate | tojson)`,

// Whole days between them
computeVia: bxl(jq`
  def seconds(d): d | tojson | fromjson | .[0:19] + "Z" | fromdateiso8601;
  if .startDate and .endDate
  then (seconds(.endDate) - seconds(.startDate)) / 86400 | round
  else null end
`),

// The latest date in a list
computeVia: bxl(jq`[.notes[].createdAt | values] | max_by(tojson)`),
```

`DATEVALUE(EndDate) - DATEVALUE(StartDate)` looks like a shorter day count, but
it is a day out in some time zones when the clocks change between the two dates.

Dates a formula builds itself are safe. `DATE`, `EDATE`, `EOMONTH`, `WEEKDAY`,
`YEARFRAC`, `DAYS` and `NETWORKDAYS` over serials such as `DATE(2026, 3, 1)` give
one answer in every time zone.

`TODAY` and `NOW` are not available in a computed at all — the `derive` profile
refuses them, because an indexed value computed once from the clock is wrong for
every later read. Nor are `isAfter` / `isBefore`, which look like plain date
comparisons but default their second argument to the current time. So:

- Compute the **fact**: a due-date serial, a span between two stored dates, a
  boolean over stored dates.
- Render the **relative phrase** in the component, where the viewer's clock and
  zone are the right ones. A computed that yields "3 days overdue" is a trap; one
  that yields the due-date serial and lets the template phrase it is not.
- If a card genuinely needs a local-time value, it belongs in the rendering
  layer. Anything indexed is computed once, server-side, for all viewers.

## 10. Memoization is per-instance and microtask-scoped

A BXL `computeVia` caches its result per card instance until the current microtask
ends, which collapses the repeated synchronous reads a serialization or search
pass makes. Glimmer flushes re-renders synchronously at the end of an action, so
an action that **reads a formula and then writes one of that formula's inputs in
the same burst** paints once with the cached value. It heals on the next change
to that card. Write-only actions never see it.

In such an action, write the inputs first, or work from the inputs instead of
reading the formula. The `memoize: false` option that turns the cache off is
rejected in a definition (`bxl-options`); `as` is the only option allowed.

## 11. `{ as: FieldDef }` for structured output

An expression yields plain JSON. When the field's type is a `FieldDef`, pass
`as` so the value is rebuilt as an instance the serializer can identify — object
keys map to the field def's `@field` names, nested `contains` values materialize
as their own field-def instances, and each element of an array output gets the
same treatment. Scalars and null pass through untouched.

```ts
export class RiskBandField extends FieldDef {
  static displayName = 'Risk Band';
  @field label = contains(StringField);
  @field score = contains(NumberField);
  @field flags = containsMany(StringField);
}

@field riskBand = contains(RiskBandField, {
  computeVia: bxl(
    jq`{
      label: (if .lossRatio >= 0.8 then "High" else "Low" end),
      score: ((.lossRatio * 100) | round),
      flags: (if .lossRatio >= 0.8 then ["review"] else [] end)
    }`,
    { as: RiskBandField },
  ),
});

// containsMany — one materialized instance per element
@field claimBands = containsMany(RiskBandField, {
  computeVia: bxl(
    jq`[.claims[] | { label: .severityBand, score: .paidAmount }]`,
    { as: RiskBandField },
  ),
});
```

Without `as`, a structured value reaches the serializer as an anonymous object
and fails to identify.

## 12. Reading the card itself: type name, metadata, URLs, formatting

A few inputs a formula needs aren't fields. Builtins read them, and each is
allowed in `derive`. Reach for these instead of a JavaScript `computeVia`:

| Instead of this JavaScript | Write | Gives |
| --- | --- | --- |
| `` `Untitled ${this.constructor.displayName}` `` | `"Untitled " & cardDisplayName()` | The display name of the card's type |
| `getCardMeta(this, 'lastModified')` | `cardMeta("lastModified")` | When the card last changed, in seconds |
| `new URL(this.logoURL, this[relativeTo])` | `resolveURL(LogoURL)` | The URL resolved against the card's id, or a field value's card |
| `this.amount.toLocaleString()` | `formatNumber(Amount)` or `formatNumber(Amount, 2)` | `1,234,567.5` / `1,234,567.50`, the same in every browser |
| A regex chain that strips Markdown, then counts words | `words(markdownText(Body))` | The word count a reader sees |

```ts
@field cardTitle = contains(StringField, {
  computeVia: bxl`IF(LEN(TRIM(CardInfo.Name)) > 0, CardInfo.Name, IF(LEN(TRIM(Headline)) > 0, TRIM(Headline), "Untitled " & cardDisplayName()))`,
});
```

This reads `cardInfo.name` first, as every `cardTitle` override does, and
falls back on an empty or blank headline. `ISBLANK` is false for `""` and for
whitespace, so it can't stand in for `this.headline?.trim() ||`.

- **Write the parentheses.** `cardDisplayName()` calls the builtin in any
  casing, but a bare PascalCase `CardDisplayName` is read as a field label and
  gives `null`.
- **They read the card the formula runs on, or what a path reached.**
  `Customer | cardDisplayName()` names the linked card's type, and inside a
  `FieldDef` `cardDisplayName()` names the field type. Parenthesize a pipe
  inside a list: `[(Customer | cardDisplayName()), Title]`.
- **Plain data reads as `null`.** A value that isn't a card or field value has
  no type, metadata or location, and a relative reference with nothing to
  resolve against gives `null`. `resolveURL(ref, base)` takes an explicit base.
- **A prefix-form id stays in its realm.** `resolveURL` returns a
  `@scope/name/…` reference unchanged, and against a prefix-form id `/` and
  `..` stop at the realm's root: `resolveURL("/images/a.png")` on
  `@cardstack/catalog/Listing/l-1` gives `@cardstack/catalog/images/a.png`.
- **`formatNumber` is always `en-US`.** Indexing runs on a server whose locale
  isn't the viewer's, so the formula pins one. Show a viewer's own locale in
  the template instead.
- **`cardMeta` reads only `lastModified`.** The realm fills in the card's
  other metadata (`realmInfo`, `resourceCreatedAt`) after indexing or when it
  serves the card, so any other key is an error rather than a stored value
  that disagrees with the live card. Read those in the template.
- **No relative time.** `cardMeta("lastModified")` is a fixed timestamp; "3
  days ago" still belongs in the template (§9).

## Reviewing a card's BXL

1. Every aggregate argument that iterates is collected — `SUM([Claims[].Paid])`,
   never `SUM(Claims[].Paid)` — and no scalar parameter is.
2. Every `\(…)` source is tagged, and every label inside `\(…)` is a jq path.
3. Every divisor that can be blank is guarded; every `&` on a blank-able operand
   is guarded or rewritten as `CONCAT` / `TEXTJOIN`.
4. Date output is a date, a serial or a span, not a rendered phrase, and no date
   field is compared or subtracted without converting it first.
5. Aggregates over query-backed inverses are display values, not filter or sort
   keys — and a field left to lag says so in a comment. The inverse holds a
   bounded page (500 by default), so an aggregate over one that can exceed it is
   short unless the field declares a bigger page; a count reads
   `totalMatchCount` instead of aggregating.
6. Output shaped as an object or an array of objects for a `FieldDef`-typed field
   has `{ as: … }`.
7. Every `computeVia` is `` bxl`…` `` or `bxl(…)` around a tagged literal: no
   JavaScript function, `expression(…)`, plain string or JavaScript `${…}`, and
   no option but `as`.
8. A helper shared between cards is an exported `def` literal named for its
   def, and every formula that calls it passes it, and every helper it calls,
   with `bxl.with({ … })`.
9. Every function name is spelled the way the catalog spells it — a typo indexes
   as an error, not as a blank.

## Where these rules are pinned

In `cardstack/boxel`, the behavior above is locked down by tests, which are the
place to check a detail or add a case:

- `packages/bxl/tests/boxel/authoring-skill-claims.ts` — this skill's own drift
  guard: for each claim above it asserts the snippet still appears in this file
  and still behaves as described. Editing an example here means editing that
  suite too.
- `packages/host/tests/helpers/cards/bxl-tracking.ts` — the worked example this
  skill draws on: an insurance domain exercising all three tags, linked and
  query-backed traversal, null tolerance, sentinels, and `{ as: … }`.
- `packages/host/tests/integration/bxl-expression-test.gts` — the factory on
  real cards, including the memoization contract.
- `packages/host/tests/integration/bxl-platform-module-test.gts` — the platform
  module end to end, and the query-backed first-pass/converge contract.
- `packages/host/tests/integration/bxl-cyclic-graph-test.gts` — the `{ id }`
  clip and structural operations across a cycle.
- `packages/bxl/tests/boxel/` — null tolerance, tag dispatch, the `\(…)`
  preservation rule, sentinel catching, `as` materialization over plain
  objects, and `bxl.with` helper scope (`expression-factory.ts` §11c).
- `packages/bxl/docs/` — `syntax-modes.md` (call-site modes), `profiles.md`
  (the `derive` contract), `formulas.md` (the Excel matrix),
  `realm-composition.md` (threading inputs into child field defs).

## Adjacent skills

- Query-backed `linksToMany` and inbound-reference lookups —
  [`boxel-patterns`](../boxel-patterns/SKILL.md), pattern
  `automate-linked-to-me-lookup`.
- Field types, formats, and templates — [`boxel`](../boxel/SKILL.md).
  Silent-failure traps outside BXL —
  [`boxel-workspace-cardinal-rules`](../boxel-workspace-cardinal-rules/SKILL.md).
- Why a card failed to index or holds broken links —
  [`diagnosing-broken-links.md`](../boxel/references/diagnosing-broken-links.md).

- A `where` predicate in a realm policy, which validates against the `policy`
  profile rather than `derive` — membership spelling, the refused partial-match
  builtins, and what compiles to a search filter —
  [`realm-policy-authoring`](../realm-policy-authoring/SKILL.md) §6–§8.

The engine itself — the compiler, the jq runtime, the formula libraries, the
mutation and authorization profiles — is documented in `packages/bxl/docs/` and
is not this skill's subject.
