# Formulas: `computeVia`, helpers and what a formula may do

The entries for `computeVia` and the BXL formulas in it. [`definitions.md`](definitions.md) has the entries for the rest of a definition, and [`SKILL.md`](../SKILL.md) says which rollout stage these entries describe (stage 1).

Each rejected form has one reason code, and the code is its entry's heading. An entry has the rule, an allowed example, a rejected example and the fix. Every example starts with these imports, which it leaves out. Imports from anywhere else are written in the example, and an example that needs a second module names each one in a comment on its first line.

```ts
import {
  CardDef,
  FieldDef,
  contains,
  containsMany,
  field,
  linksTo,
  linksToMany,
} from '@cardstack/base/card-api';
import enumField from '@cardstack/base/enum';
import { markDefinition } from '@cardstack/base/mark-definition';
import NumberField from '@cardstack/base/number';
import StringField from '@cardstack/base/string';
import { bxl, fx, jq } from '@cardstack/bxl';
```

## Computed fields

A computed field's `computeVia` is a formula in BXL, Boxel's expression language. [`bxl-authoring`](../../bxl-authoring/SKILL.md) covers writing one well. It takes one of two forms:

- The tag, `` bxl`…` ``, for a readable formula. This is the usual form.
- The call, ``bxl(jq`…`)`` or ``bxl(fx`…`)``, for a formula in jq, or one whose result is a compound field. For that, `{ as: SomeField }` names the field class to build.

In a readable formula, name a field in PascalCase: `TaxRate` reads the field `taxRate`. A name in quotes is text, so `"Tax Rate"` is those words and not the field. In jq, write `.taxRate`.

The dot form works in a readable formula too, and some names need it. `End`, `Then`, `Else`, `As` and other jq keywords are syntax errors, `X`, `Q1` and `URL` are read as function calls, and `Not` gives `false` with no error. For fields with those names, write `.end`, `.x`, `.q1`, `.URL` and `.not`.

```ts
export class BadgeField extends FieldDef {
  @field label = contains(StringField);
  @field tone = contains(StringField);
}

export class Order extends CardDef {
  @field firstName = contains(StringField);
  @field lastName = contains(StringField);
  @field prices = containsMany(NumberField);

  @field buyer = contains(StringField, {
    computeVia: bxl`TEXTJOIN(" ", TRUE, FirstName, LastName)`,
  });
  @field total = contains(NumberField, {
    computeVia: bxl`SUM(Prices)`,
  });
  @field badge = contains(BadgeField, {
    computeVia: bxl(
      jq`if (.prices | length) > 10 then { label: "Bulk", tone: "green" } else { label: "Standard", tone: "gray" } end`,
      { as: BadgeField },
    ),
  });
}
```

### `js-compute`

`computeVia` is a BXL formula. A JavaScript function is rejected, and so is the name of a function or of a formula kept in a constant.

From stage 2 on, lint reports every JavaScript function. The realm server first tries to translate the function to BXL, and can still index the definition in Node when that works. Don't rely on it: many functions don't translate, and a small edit can turn one that does into one that doesn't.

**Allowed**

```ts
export class Person extends CardDef {
  @field firstName = contains(StringField);
  @field lastName = contains(StringField);
  @field fullName = contains(StringField, {
    computeVia: bxl`TEXTJOIN(" ", TRUE, FirstName, LastName)`,
  });
}
```

**Rejected**

```ts
export class Person extends CardDef {
  @field firstName = contains(StringField);
  @field lastName = contains(StringField);
  @field fullName = contains(StringField, {
    computeVia: function (this: Person) {
      return `${this.firstName ?? ''} ${this.lastName ?? ''}`.trim();
    },
  });
}
```

**Fix:** rewrite the function as a formula. Joining text with `&` writes an empty field as `null`, so use `TEXTJOIN` or `CONCAT` when a field may be empty. If the value is only displayed, never searched or read by another field, compute it in a getter or a template instead. If the value is already a formula, write it here, with its `bxl`: `` fx`…` `` alone isn't one.

### `bxl-string-form`

A formula is a template literal with a tag. A plain string is rejected, and so are the older names `expression` and `expr`, and a literal kept in a constant, as in `bxl(formula)`.

**Allowed**

```ts
export class Line extends CardDef {
  @field price = contains(NumberField);
  @field double = contains(NumberField, { computeVia: bxl`Price * 2` });
  @field triple = contains(NumberField, { computeVia: bxl(jq`.price * 3`) });
}
```

**Rejected**

```ts
import { expression } from '@cardstack/bxl';

export class Line extends CardDef {
  @field price = contains(NumberField);
  @field double = contains(NumberField, { computeVia: bxl('Price * 2') });
  @field triple = contains(NumberField, {
    computeVia: expression(jq`.price * 3`),
  });
}
```

**Fix:** from stage 2 on, `run-realm-code` and `boxel file lint --fix` fix most of these when they save, and so does **Format with Boxel** in code mode. By hand, change `bxl('…')` and `expression('…')` to `` bxl`…` ``, and ``expression(jq`…`)`` to ``bxl(jq`…`)``. If the call has `{ as }`, write ``bxl(fx`…`, { as: SomeField })``. If the literal is in a constant, move it into the call. In a string BXL's interpolation is written `\\(…)`. In a template literal it has one backslash, `\(…)`.

### `bxl-interpolation`

A formula is fixed text. A JavaScript `${…}` inside it, or a formula joined together with `+`, is rejected. BXL has its own interpolation, `\(…)`, which is fine. In the browser, a `${…}` in the `` bxl`…` `` tag fails too, and its module doesn't load.

**Allowed**

```ts
export class Line extends CardDef {
  @field price = contains(NumberField);
  @field label = contains(StringField, { computeVia: bxl`"Costs \(.price)"` });
  @field withTax = contains(NumberField, { computeVia: bxl`Price * 1.0825` });
}
```

**Rejected**

```ts
const TAX = 1.0825;

export class Line extends CardDef {
  @field price = contains(NumberField);
  @field withTax = contains(NumberField, {
    computeVia: bxl(fx`Price * ${TAX}`),
  });
}
```

**Fix:** write the value into the formula. To share a value between formulas, put it in a [helper](#sharing-formulas-with-helpers).

### `bxl-options`

The only option a formula takes is `{ as: SomeField }`, where `SomeField` is a field definition that its module exports, or the type of one of the card's own fields.

**Allowed**

```ts
export class RangeField extends FieldDef {
  @field low = contains(NumberField);
  @field high = contains(NumberField);
}

export class Survey extends CardDef {
  @field scores = containsMany(NumberField);
  @field range = contains(RangeField, {
    computeVia: bxl(jq`{ low: (.scores | min), high: (.scores | max) }`, {
      as: RangeField,
    }),
  });
}
```

**Rejected**

```ts
export class Survey extends CardDef {
  @field scores = containsMany(NumberField);
  @field best = contains(NumberField, {
    computeVia: bxl(jq`.scores | max`, { memoize: false }),
  });
}
```

**Fix:** remove every option but `as`, and export the class that `as` names. If you remove `schema`, first change each quoted field name to PascalCase, since without `schema` a quoted name is text.

### `bxl-syntax`

A formula, and every helper it uses, is valid BXL. This fails in the browser too: the module doesn't load.

**Allowed**

```ts
export class Line extends CardDef {
  @field price = contains(NumberField);
  @field quantity = contains(NumberField);
  @field total = contains(NumberField, { computeVia: bxl`Price * Quantity` });
}
```

**Rejected**

```ts
export class Line extends CardDef {
  @field price = contains(NumberField);
  @field quantity = contains(NumberField);
  @field total = contains(NumberField, { computeVia: bxl`Price * (Quantity` });
}
```

**Fix:** correct the error the message describes. If it is an unexpected keyword and the name is a field, such as `End`, write it with a dot, as in `.end`.

## Sharing formulas with helpers

A helper is a BXL `def`, alone in an exported `fx` or `jq` literal. Any module can import it, and a card declared below it in the same module can use it too. A formula that calls a helper names it in `bxl.with({ … })`, before the tag or the call. Separate a helper's arguments with `;`.

```ts
// money.gts
export const netOf = fx`def netOf(amount; pct): amount - amount * pct / 100;`;
export const atLeast = fx`def atLeast(amount; least): IF(amount < least, least, amount);`;
```

```ts
// invoice.gts
import { netOf } from './money';
import * as money from './money';

export class Invoice extends CardDef {
  @field subtotal = contains(NumberField);
  @field discount = contains(NumberField);
  @field net = contains(NumberField, {
    computeVia: bxl.with({ netOf })`netOf(Subtotal; Discount)`,
  });
  @field due = contains(NumberField, {
    computeVia: bxl.with({ netOf, atLeast: money.atLeast })(
      jq`atLeast(netOf(.subtotal; .discount); 0)`,
    ),
  });
}
```

The codes in this section fail in the browser too, except `with-not-literal` and `helper-name-mismatch`.

### `with-not-literal`

`bxl.with` takes an object literal with no spread. Each value is a helper imported by name, a member of a namespace import such as `money.netOf`, or a helper from the card's own module. A helper from the same module has to be exported and declared above the card. One declared below the card fails in the browser too, because the class reads it before it has a value. A default import is rejected.

**Allowed**

```ts
// money.gts
export const netOf = fx`def netOf(amount; pct): amount - amount * pct / 100;`;
```

```ts
// order.gts
import { netOf } from './money';

export class Order extends CardDef {
  @field price = contains(NumberField);
  @field net = contains(NumberField, {
    computeVia: bxl.with({ netOf })`netOf(Price; 10)`,
  });
}
```

**Allowed**

```ts
export const netOf = fx`def netOf(amount; pct): amount - amount * pct / 100;`;

export class Order extends CardDef {
  @field price = contains(NumberField);
  @field net = contains(NumberField, {
    computeVia: bxl.with({ netOf })`netOf(Price; 10)`,
  });
}
```

**Rejected**

```ts
import * as money from './money';

export class Order extends CardDef {
  @field price = contains(NumberField);
  @field net = contains(NumberField, {
    computeVia: bxl.with({ ...money })`netOf(Price; 10)`,
  });
}
```

**Rejected**

```ts
export class Order extends CardDef {
  @field price = contains(NumberField);
  @field net = contains(NumberField, {
    computeVia: bxl.with({ netOf })`netOf(Price; 10)`,
  });
}

export const netOf = fx`def netOf(amount; pct): amount - amount * pct / 100;`;
```

**Fix:** name each helper the formula uses. If the helper is in the same module as the card, export it and move it above the card.

### `unknown-helper`

A formula can call BXL's built-in functions and the helpers passed to `bxl.with`, and nothing else. Importing a helper, or defining it in the same module, isn't enough. In a readable formula, a field written in lowercase, such as `price`, looks like a call and gets this code too. When one helper calls another, pass both.

**Allowed**

```ts
// money.gts
export const netOf = fx`def netOf(amount; pct): amount - amount * pct / 100;`;
```

```ts
// order.gts
import { netOf } from './money';

export class Order extends CardDef {
  @field price = contains(NumberField);
  @field net = contains(NumberField, {
    computeVia: bxl.with({ netOf })`netOf(Price; 10)`,
  });
}
```

**Rejected**

```ts
export class Order extends CardDef {
  @field price = contains(NumberField);
  @field net = contains(NumberField, {
    computeVia: bxl`netOf(Price; 10)`,
  });
}
```

**Fix:** add the helper to `bxl.with({ … })`, importing it first if it is in another module, or correct the function's name or its number of arguments. If the name is a field, write it in PascalCase, as in `Price`, or with a dot, as in `.price`.

### `with-key-mismatch`

Each key in `bxl.with({ … })` is the name after `def` in the helper.

**Allowed**

```ts
// money.gts
export const netOf = fx`def netOf(amount; pct): amount - amount * pct / 100;`;
```

```ts
// order.gts
import { netOf as net } from './money';

export class Order extends CardDef {
  @field price = contains(NumberField);
  @field discounted = contains(NumberField, {
    computeVia: bxl.with({ netOf: net })`netOf(Price; 10)`,
  });
}
```

**Rejected**

```ts
// money.gts
export const netOf = fx`def netOf(amount; pct): amount - amount * pct / 100;`;
```

```ts
// order.gts
import { netOf } from './money';

export class Order extends CardDef {
  @field price = contains(NumberField);
  @field discounted = contains(NumberField, {
    computeVia: bxl.with({ net: netOf })`net(Price; 10)`,
  });
}
```

**Fix:** use the `def`'s name as the key, and call it by that name in the formula.

### `helper-name-mismatch`

A helper is exported under the name after its `def`.

**Allowed**

```ts
// money.gts
export const netOf = fx`def netOf(amount; pct): amount - amount * pct / 100;`;
```

**Rejected**

```ts
// money.gts
export const discount = fx`def netOf(amount; pct): amount - amount * pct / 100;`;
```

```ts
// order.gts
import { discount } from './money';

export class Order extends CardDef {
  @field price = contains(NumberField);
  @field net = contains(NumberField, {
    computeVia: bxl.with({ netOf: discount })`netOf(Price; 10)`,
  });
}
```

**Fix:** give the export and the `def` the same name.

### `helper-not-one-def`

A helper literal holds one `def` and nothing after it. Anything else imported by name and passed as a helper, such as a function or a value from an npm package, gets this code too. A function written in the card's own module gets `with-not-literal`, and fails in the browser too, because it isn't a BXL helper.

**Allowed**

```ts
// text.gts
export const initial = jq`def initial(s): s[0:1];`;
export const initials = jq`def initials(a; b): initial(a) + initial(b);`;
```

```ts
// person.gts
import { initial, initials } from './text';

export class Person extends CardDef {
  @field first = contains(StringField);
  @field last = contains(StringField);
  @field monogram = contains(StringField, {
    computeVia: bxl.with({ initial, initials })`initials(First; Last)`,
  });
}
```

**Rejected**

```ts
// text.gts
export const initials = jq`def initials(a; b): initial(a) + initial(b); def initial(s): s[0:1];`;
```

```ts
// person.gts
import { initials } from './text';

export class Person extends CardDef {
  @field first = contains(StringField);
  @field last = contains(StringField);
  @field monogram = contains(StringField, {
    computeVia: bxl.with({ initials })`initials(First; Last)`,
  });
}
```

**Fix:** export each `def` as a helper of its own, and pass every one the formula needs.

### `helper-shadows-builtin`

A helper can't have the name of a built-in function that a readable formula would call instead. Capital letters don't tell them apart, so `sum` is taken by `SUM`.

**Allowed**

```ts
// math.gts
export const addUp = fx`def addUp(a; b): a + b;`;
```

```ts
// trip.gts
import { addUp } from './math';

export class Trip extends CardDef {
  @field out = contains(NumberField);
  @field back = contains(NumberField);
  @field miles = contains(NumberField, {
    computeVia: bxl.with({ addUp })`addUp(Out; Back)`,
  });
}
```

**Rejected**

```ts
// math.gts
export const sum = jq`def sum(a; b): a + b;`;
```

```ts
// trip.gts
import { sum } from './math';

export class Trip extends CardDef {
  @field out = contains(NumberField);
  @field back = contains(NumberField);
  @field miles = contains(NumberField, {
    computeVia: bxl.with({ sum })`sum(Out; Back)`,
  });
}
```

**Fix:** use the built-in function, or rename the helper.

### `recursive-helper`

A helper can't call itself, directly or through other helpers.

**Allowed**

```ts
// math.gts
export const factorial = jq`def factorial(n): reduce range(1; n + 1) as $i (1; . * $i);`;
```

```ts
// puzzle.gts
import { factorial } from './math';

export class Puzzle extends CardDef {
  @field pieces = contains(NumberField);
  @field orders = contains(NumberField, {
    computeVia: bxl.with({ factorial })(jq`factorial(.pieces)`),
  });
}
```

**Rejected**

```ts
// math.gts
export const factorial = jq`def factorial(n): if n <= 1 then 1 else n * factorial(n - 1) end;`;
```

```ts
// puzzle.gts
import { factorial } from './math';

export class Puzzle extends CardDef {
  @field pieces = contains(NumberField);
  @field orders = contains(NumberField, {
    computeVia: bxl.with({ factorial })(jq`factorial(.pieces)`),
  });
}
```

**Fix:** use `reduce`, `map` or a built-in function over a list or a `range`.

## What a formula may do

A formula's value is stored when the card is indexed, so it can depend only on the card and the cards it links to: `Customer.Name` reads through a link. It can't read the clock, a random number or who is looking, and it can't change data. These rules are BXL's `derive` profile. They apply to every formula and to every helper it reaches, and they fail in the browser too: the module doesn't load.

### `derive-call-banned`

A formula can't call a function whose answer changes from one run to the next, such as `NOW()`, `TODAY()` or `RAND()`. That includes `isAfter` and others that use the current time when you leave out a date, even if you pass both. It also can't call one that reads or acts outside the card, such as `env`, `input` or `error`.

**Allowed**

```ts
export class Person extends CardDef {
  @field birthYear = contains(NumberField);
  @field turns18 = contains(NumberField, { computeVia: bxl`BirthYear + 18` });
}
```

**Allowed**

```ts
import BooleanField from '@cardstack/base/boolean';
import DateField from '@cardstack/base/date';

export class Delivery extends CardDef {
  @field due = contains(DateField);
  @field arrived = contains(DateField);
  @field late = contains(BooleanField, {
    computeVia: bxl`.due != null and .arrived != null and (.arrived | tojson) > (.due | tojson)`,
  });
}
```

**Rejected**

```ts
export class Person extends CardDef {
  @field birthYear = contains(NumberField);
  @field age = contains(NumberField, {
    computeVia: bxl`YEAR(TODAY()) - BirthYear`,
  });
}
```

**Fix:** store the date itself, and work out an age or "3 days ago" in the template that shows it. To compare two dates or date-times, compare their `tojson` text and check that both are set, as `late` does above. On two date fields that are set, `<` and `>` are always false and `=` is always true, with no error. For a random value, set a field when the card is created and read that. In place of `error`, return `null`.

### `derive-context-banned`

A formula can't read who is making a request, or the card before and after a change: `@User`, `$new`, `$old` and the like.

**Allowed**

```ts
export class Task extends CardDef {
  @field owner = contains(StringField);
  @field label = contains(StringField, {
    computeVia: bxl`CONCAT("For ", Owner)`,
  });
}
```

**Rejected**

```ts
export class Task extends CardDef {
  @field label = contains(StringField, {
    computeVia: bxl`"For " & @User.name`,
  });
}
```

**Fix:** save the value in a field of the card and read that field.

### `derive-try-banned`

A formula can't use jq's `try` or `try … catch`. The short form, `?`, is allowed.

**Allowed**

```ts
export class Reading extends CardDef {
  @field raw = contains(StringField);
  @field value = contains(NumberField, {
    computeVia: bxl(jq`(.raw | tonumber?) // 0`),
  });
}
```

**Rejected**

```ts
export class Reading extends CardDef {
  @field raw = contains(StringField);
  @field value = contains(NumberField, {
    computeVia: bxl(jq`try (.raw | tonumber) catch 0`),
  });
}
```

**Fix:** use `?` with `//` for a default, or test the value first with `if` or `IF`.

### `derive-assignment-banned`

A formula returns a value and can't change one, so jq's `=`, `|=`, `+=` and the other assignments are rejected. In a readable formula `=` compares two values, which is fine.

**Allowed**

```ts
export class Article extends CardDef {
  @field tags = containsMany(StringField);
  @field sortedTags = containsMany(StringField, {
    computeVia: bxl(jq`.tags | sort`),
  });
}
```

**Rejected**

```ts
export class Article extends CardDef {
  @field tags = containsMany(StringField);
  @field sortedTags = containsMany(StringField, {
    computeVia: bxl(jq`(.tags |= sort) | .tags`),
  });
}
```

**Fix:** return the new value with a pipe or `map`.

### `derive-recursive-descent-banned`

A formula can't use jq's `..`, which visits every value in the card and in the cards it links to.

**Allowed**

```ts
export class Budget extends CardDef {
  @field amounts = containsMany(NumberField);
  @field total = contains(NumberField, {
    computeVia: bxl(jq`.amounts | add`),
  });
}
```

**Rejected**

```ts
export class Budget extends CardDef {
  @field amounts = containsMany(NumberField);
  @field total = contains(NumberField, {
    computeVia: bxl(jq`[.. | numbers] | add`),
  });
}
```

**Fix:** name the fields the formula reads.

### `derive-control-flow-banned`

A formula can't use jq's `label` and `break`.

**Allowed**

```ts
export class Course extends CardDef {
  @field scores = containsMany(NumberField);
  @field firstPass = contains(NumberField, {
    computeVia: bxl(jq`[.scores[] | select(. >= 60)][0]`),
  });
}
```

**Rejected**

```ts
export class Course extends CardDef {
  @field scores = containsMany(NumberField);
  @field firstPass = contains(NumberField, {
    computeVia: bxl(
      jq`label $found | .scores[] | select(. >= 60) | (., break $found)`,
    ),
  });
}
```

**Fix:** collect the matches in a list and take the first, as above.

### `derive-format-banned`

A formula can't use jq's format filters, such as `@json`, `@csv` and `@uri`.

**Allowed**

```ts
export class Report extends CardDef {
  @field rows = containsMany(StringField);
  @field line = contains(StringField, {
    computeVia: bxl(jq`.rows | join(",")`),
  });
}
```

**Rejected**

```ts
export class Report extends CardDef {
  @field rows = containsMany(StringField);
  @field line = contains(StringField, {
    computeVia: bxl(jq`.rows | @csv`),
  });
}
```

**Fix:** use a function instead, such as `join` for a list or `tojson` for `@json`.

### `derive-def-recursive`

A `def` written inside a formula, or inside a helper, can't call itself. This is the same rule as [`recursive-helper`](#recursive-helper), for a `def` that isn't passed with `bxl.with`.

**Allowed**

```ts
export class Countdown extends CardDef {
  @field start = contains(NumberField);
  @field steps = containsMany(NumberField, {
    computeVia: bxl(jq`def down(n): [range(0; n)] | reverse; down(.start)`),
  });
}
```

**Rejected**

```ts
export class Countdown extends CardDef {
  @field start = contains(NumberField);
  @field steps = containsMany(NumberField, {
    computeVia: bxl(
      jq`def down(n): if n <= 0 then [] else [n - 1] + down(n - 1) end; down(.start)`,
    ),
  });
}
```

**Fix:** use `range`, `reduce` or `map`.
