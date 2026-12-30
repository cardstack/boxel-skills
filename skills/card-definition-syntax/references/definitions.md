# Definitions: names, classes, fields, primitives and operations

The entries for everything in a card or field definition except its formulas. [`formulas.md`](formulas.md) has the entries for `computeVia` formulas, and [`SKILL.md`](../SKILL.md) says what a rejected form does in each indexing stage.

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

## Platform names

The **platform functions** are the ones a definition is built from:

| Name                                                          | Import it from                    |
| ------------------------------------------------------------- | --------------------------------- |
| `field`, `contains`, `containsMany`, `linksTo`, `linksToMany` | `@cardstack/base/card-api`        |
| `operation`                                                   | `@cardstack/base/operations`      |
| `enumField` (the default export)                              | `@cardstack/base/enum`            |
| `markDefinition`                                              | `@cardstack/base/mark-definition` |
| `bxl`, `fx`, `jq`                                             | `@cardstack/bxl`                  |

They are recognized by their import, not by their spelling. An alias or a namespace import works, and a function of your own called `contains` is just a function:

```ts
import { field as f, contains as has } from '@cardstack/base/card-api';
import * as cardApi from '@cardstack/base/card-api';

export class Note extends cardApi.CardDef {
  @f title = has(StringField);
  @cardApi.field body = cardApi.contains(StringField);
}
```

Import each one directly from the module in the table. The parser never follows an import, so it doesn't recognize a platform function that another realm module re-exports. A `@field` or `@operation`, or a field call under `@field`, imported that way is rejected (`platform-name-not-imported`). For the base realm's modules, the `https://cardstack.com/base/` URL works too, except for `markDefinition`.

### `platform-name-not-static`

Use a platform function only where it does its work: `@field` and `@operation` as decorators, the field functions and `enumField` called where the field or class is defined, and `bxl`, `fx` and `jq` as tags or calls. Don't assign one to another name, pass it to a function, wrap it in a function of your own, or reach it with a computed key such as `cardApi['field']`.

**Allowed**

```ts
export class Contact extends CardDef {
  @field email = contains(StringField);
}
```

**Rejected**

```ts
const stored = field;

export class Contact extends CardDef {
  @stored email = contains(StringField);
}
```

**Fix:** write the platform function out at each place you use it. To give it a shorter name, rename it in the import: `import { field as stored }`.

### `platform-name-not-imported`

Import `field`, `operation` and the field functions straight from the module in the table above. A member whose `@field` or `@operation` decorator comes from any other module is rejected, and so is a `@field` whose `contains`, `containsMany`, `linksTo` or `linksToMany` call does, even when that module re-exports the card API's own function. The browser follows the re-export and gets a field, but the parser can't see that, so it would leave the field out.

**Allowed**

```ts
export class Contact extends CardDef {
  @field email = contains(StringField);
}
```

**Rejected**

```ts
import { field as stored, contains as has } from './card-api-helpers';

export class Contact extends CardDef {
  @stored email = has(StringField);
}
```

**Fix:** import each one from `@cardstack/base/card-api`, or `@cardstack/base/operations` for `operation`.

### `compiled-decorator`

A file that holds compiled output, such as one saved back from the transpiled module, applies each field in a `static { … }` block instead of declaring it with `@field`. The browser runs it and gets the fields, but the parser reads only the source form, so the definition is rejected.

**Allowed**

```ts
export class Contact extends CardDef {
  @field email = contains(StringField);
}
```

**Rejected**

```ts
export class Contact extends CardDef {
  static {
    dt7948.g(this.prototype, 'email', [field], function () {
      return contains(StringField);
    });
  }
}
```

**Fix:** replace the file with its source, where each field is written as `@field name = contains(Type)`.

## Classes

A module may export any number of definitions, and a class doesn't have to be exported to be used as a field type or a parent in the same module. `export { A, B as C }`, `export { A } from './a'` and `export *` all work.

The realm server finds the definitions itself, by following each `extends` until it reaches a card or field class of the base realm. `markDefinition` doesn't affect that. An exported `enumField(…)` doesn't need it, and the compiler refuses it around a call that isn't exported.

The second argument of `enumField` is an object literal with no spread. Its `displayName` and `icon` follow the same rules as a class's, and its `options` may be any JavaScript.

```ts
export const Priority = enumField(StringField, {
  displayName: 'Priority',
  options: ['low', 'high'],
});

const Size = enumField(StringField, { options: ['S', 'M', 'L'] });

export class Shirt extends CardDef {
  @field priority = contains(Priority);
  @field size = contains(Size);
  @field fit = contains(enumField(StringField, { options: ['slim', 'loose'] }));
}
```

### `non-literal-extends`

`extends` names a class: one you import, one in the same module, or a member of a namespace import such as `base.CardDef`. It can't be a call or any other expression, or a constant that holds a class, as in `const Base = withTimestamps(CardDef)`. The first argument of an `enumField` follows the same rule and gets this code too.

**Allowed**

```ts
import { Timestamped } from './timestamped';

export class Ticket extends Timestamped {
  @field title = contains(StringField);
}
```

**Rejected**

```ts
import { withTimestamps } from './mixins';

export class Ticket extends withTimestamps(CardDef) {
  @field title = contains(StringField);
}
```

**Fix:** write what the mixin adds as a class of its own that extends `CardDef`, and extend that class. When a card needs fields from two places, put each set in a `FieldDef` and contain it.

### `class-factory`

A definition is a class declaration or an `enumField(…)` call. A class that any other function returns can't be read, and neither can a class expression assigned to a name. An export whose value is a call to a function that declares a class or calls `enumField` is rejected, with or without `markDefinition` around the call. A parent or a field's type follows the same rule, so it can't be a function, a constant that holds a class, or a class that extends no card or field class.

**Allowed**

```ts
export const Status = enumField(StringField, { options: ['open', 'closed'] });
```

**Rejected**

```ts
// status-field.gts
export function statusField(options: string[]) {
  return class Status extends FieldDef {
    static options = options;
  };
}
```

```ts
// example.gts
import { statusField } from './status-field';

export const Status = statusField(['open', 'closed']);
```

**Rejected**

```ts
class Dimensions {
  width = 0;
}

export class Parcel extends CardDef {
  @field size = contains(Dimensions);
}
```

**Fix:** if the function calls `enumField`, call `enumField` directly instead. Otherwise write the class out as `export class Status extends FieldDef { … }`. If a parent or field type is a class that extends no card or field class, make it extend `FieldDef` or `CardDef` and declare its properties with `@field`. If it is a constant or a function, name the class itself.

### `non-realm-definition`

Definitions come only from modules that a realm serves, including the base realm and the catalog. A class from an npm package, a CDN or a module the app provides, such as `@cardstack/boxel-ui`, can't be a parent or a field type. You can still use such modules in templates and methods.

**Allowed**

```ts
import { MoneyField } from './money-field';

export class Order extends CardDef {
  @field price = contains(MoneyField);
}
```

**Rejected**

```ts
import { MoneyField } from 'https://cdn.example.com/money-field.js';

export class Order extends CardDef {
  @field price = contains(MoneyField);
}
```

**Fix:** copy the definition into a realm and import it from there.

### `non-literal-display-name`

`static displayName`, and the `displayName` of an `enumField`, is a string literal. A definition without one inherits its parent's. One that extends a class with this code gets it too, even when it declares its own, because the index stores the name of every ancestor. An `enumField` whose second argument is a variable or holds a spread gets this code too, because the parser can't tell whether it sets a `displayName` or an `icon`.

**Allowed**

```ts
export class Invoice extends CardDef {
  static displayName = 'Invoice';
}
```

**Rejected**

```ts
const PREFIX = 'Acme';

export class Invoice extends CardDef {
  static displayName = `${PREFIX} Invoice`;
}
```

**Fix:** write the whole name as one string. For an `enumField`, write its second argument out as an object literal. Its `options` can still be a variable. If the code comes from a parent class, fix the parent's name.

### `non-literal-icon`

`static icon`, and the `icon` of an `enumField`, is the name of a component. The best custom icon is a constant that holds a template with one `<svg>` of fixed markup, because its markup can be read without rendering it. That means only SVG elements, with no `{{…}}`, component, HTML, `<style>` or `<script>` inside. Any other component is allowed too, but has to be rendered. Icons imported from `@cardstack/boxel-icons` are already in the fixed form. A template written inline or a call isn't a name, so it is rejected. So is a string, which doesn't work as an icon in the browser either.

**Allowed**

```gts
import type { TemplateOnlyComponent } from '@ember/component/template-only';

const TicketIcon = <template>
  <svg viewBox='0 0 24 24' ...attributes><path d='M3 7h18v10H3z' /></svg>
</template> satisfies TemplateOnlyComponent<{ Element: SVGSVGElement }>;

export class Ticket extends CardDef {
  static icon = TicketIcon;
}
```

**Rejected**

```gts
export class Ticket extends CardDef {
  static icon = <template>
    <svg viewBox='0 0 24 24' ...attributes><path d='M3 7h18v10H3z' /></svg>
  </template>;
}
```

**Fix:** assign the `<template>` to a constant, with `...attributes` on its `<svg>`, and set `static icon` to the constant's name. The `satisfies` in the example is for TypeScript, which otherwise refuses `...attributes`.

### `non-literal-captures`

`static captures` is an object literal with one named object literal for each capture, and no spread or computed key in either. A capture's `useAsThumbnail` is `true` or `false`, because the index stores the URL of the capture that feeds the card's thumbnail. Its other settings, such as `width` or `render`, may be any JavaScript.

**Allowed**

```ts
import type { CaptureSpec } from '@cardstack/base/card-api';

const WIDTH = 600;

export class Invoice extends CardDef {
  static captures: Record<string, CaptureSpec> = {
    preview: {
      format: 'isolated',
      width: WIDTH,
      height: 400,
      useAsThumbnail: true,
    },
  };
}
```

**Rejected**

```ts
const CAPTURES = {
  preview: {
    format: 'isolated',
    width: 600,
    height: 400,
    useAsThumbnail: true,
  },
};

export class Invoice extends CardDef {
  static captures = CAPTURES;
}
```

**Fix:** write the captures out in the class. To share them between cards, declare them on a parent class: a card inherits its parent's captures.

## Fields

A field is `@field name = contains(Type, options)`, or the same with `containsMany`, `linksTo` or `linksToMany`. The options may be left out.

### `field-initializer`

The value of a `@field` is a call to `contains`, `containsMany`, `linksTo` or `linksToMany`, written there by name. `cardApi.contains(…)` works, and `cardApi['contains'](…)` doesn't.

**Allowed**

```ts
export class Person extends CardDef {
  @field nickname = contains(StringField);
}
```

**Rejected**

```ts
import { optionalText } from './field-helpers';

export class Person extends CardDef {
  @field nickname = optionalText();
}
```

**Fix:** write the field call itself in place of the function that returns it.

### `non-reference-type`

A field's type is the name of a class, a member of a namespace import such as `money.MoneyField`, or an `enumField(…)` call. `linksTo` and `linksToMany` also take an arrow function with no braces, `() => Name`, for a card that links to itself or to a card declared later. A constant is a class's name only when its value is an `enumField(…)` call: `const Text = StringField` and `const Status = statusField([…])` can't be field types.

**Allowed**

```ts
export class Employee extends CardDef {
  @field name = contains(StringField);
  @field manager = linksTo(() => Employee);
  @field reports = linksToMany(() => Employee);
}
```

**Rejected**

```ts
import { fieldTypes } from './field-types';

export class Employee extends CardDef {
  @field name = contains(fieldTypes['name']);
}
```

**Fix:** import the class and use its own name, not a constant that holds it. Change `() => { return Name; }` to `() => Name`. For a choice between values, use `enumField`.

### `options-not-literal`

A field's options are an object literal, written there, with no spread.

**Allowed**

```ts
export class Product extends CardDef {
  @field sku = contains(StringField, { description: 'The stock code' });
}
```

**Rejected**

```ts
const shared = { description: 'The stock code' };

export class Product extends CardDef {
  @field sku = contains(StringField, { ...shared });
}
```

**Fix:** write the options out on each field.

### `unknown-option`

A field takes these options and no others:

| Option          | Value                                                                    |
| --------------- | ------------------------------------------------------------------------ |
| `computeVia`    | A [BXL formula](formulas.md#computed-fields)                             |
| `searchable`    | `true`, a string literal or an array of string literals                  |
| `query`         | An object literal of plain values, whose strings may hold `$this.<path>` |
| `description`   | A string literal                                                         |
| `eager`         | `true` or `false`                                                        |
| `configuration` | Any JavaScript                                                           |

**Allowed**

```ts
export class Product extends CardDef {
  @field name = contains(StringField, {
    description: 'Required',
    configuration: { placeholder: 'Product name' },
  });
}
```

**Rejected**

```ts
export class Product extends CardDef {
  @field name = contains(StringField, { required: true });
}
```

**Fix:** remove the option, which has no effect. Settings for how a field is edited or shown go in `configuration`.

### `non-literal-option`

The values of `searchable`, `query`, `description` and `eager` are written out as literals. A constant, a call or a `${…}` is rejected. In a `query`, a string such as `'$this.city'` reads the card's own field. `searchable` says which linked cards are searched along with this one. To leave one out, leave the option out: `false` is rejected.

**Allowed**

```ts
import { Venue } from './venue';

export class Event extends CardDef {
  @field city = contains(StringField);
  @field nearby = linksToMany(() => Venue, {
    query: {
      filter: { eq: { city: '$this.city' } },
      page: { size: 10, number: 0 },
    },
  });
}
```

**Rejected**

```ts
import { Venue } from './venue';

const nearbyVenues = { filter: { eq: { city: '$this.city' } } };

export class Event extends CardDef {
  @field city = contains(StringField);
  @field nearby = linksToMany(() => Venue, { query: nearbyVenues });
}
```

**Fix:** write the value where the option is. In a query, replace a value computed from the card with a `$this.<path>` string. Leave out a computed `on` or `type` that names the field's own type, such as `codeRef(here, './venue', 'Venue')` on a field that links to `Venue`: the query uses the field's type when it names none.

## Primitive fields

A primitive field holds one value and no fields of its own. Most cards only need the base realm's, such as `StringField` and `NumberField`. A realm may declare its own with `static [primitive]`. Its value is then stored and searched as it is, or through one of the platform's serializers when `static [fieldSerializer]` names one.

```ts
import { primitive } from '@cardstack/base/card-api';

export class SkuField extends FieldDef {
  static displayName = 'SKU';
  static [primitive]: string;
}
```

### `non-literal-serializer`

`static [fieldSerializer]` is a string literal. `as const` after it is fine.

**Allowed**

```ts
import { primitive } from '@cardstack/base/card-api';
import { fieldSerializer } from '@cardstack/runtime-common';

export class DueDateField extends FieldDef {
  static [primitive]: Date;
  static [fieldSerializer] = 'date';
}
```

**Rejected**

```ts
import { primitive } from '@cardstack/base/card-api';
import { fieldSerializer } from '@cardstack/runtime-common';

const SERIALIZER = 'date';

export class DueDateField extends FieldDef {
  static [primitive]: Date;
  static [fieldSerializer] = SERIALIZER;
}
```

**Fix:** write the serializer's name as a string.

### `unknown-serializer`

`static [fieldSerializer]` names a serializer the platform has. They are `absolute-code-ref`, `big-integer`, `boolean`, `code-ref`, `date`, `datetime`, `email`, `ethereum-address`, `image-size`, `json`, `number`, `path-specifier`, `phone`, `policy-predicate`, `route-json` and `string-to-content`. This fails in the browser too, when a card with the field is loaded or saved.

**Allowed**

```ts
import { primitive } from '@cardstack/base/card-api';
import { fieldSerializer } from '@cardstack/runtime-common';

export class WeightField extends FieldDef {
  static [primitive]: number;
  static [fieldSerializer] = 'number';
}
```

**Rejected**

```ts
import { primitive } from '@cardstack/base/card-api';
import { fieldSerializer } from '@cardstack/runtime-common';

export class WeightField extends FieldDef {
  static [primitive]: number;
  static [fieldSerializer] = 'kilograms';
}
```

**Fix:** use a name from the list, or remove the line to store the value as it is.

### `serializer-override`

A realm's class can't define `[serialize]`, `[deserialize]`, `[queryableValue]` or `[formatQuery]`. Only the base realm may.

**Allowed**

```ts
import { primitive } from '@cardstack/base/card-api';
import { fieldSerializer } from '@cardstack/runtime-common';

export class WorkEmailField extends FieldDef {
  static [primitive]: string;
  static [fieldSerializer] = 'email';
}
```

**Rejected**

```ts
import { primitive, queryableValue } from '@cardstack/base/card-api';

export class WorkEmailField extends FieldDef {
  static [primitive]: string;
  static [queryableValue](value: string) {
    return value.toLowerCase();
  }
}
```

**Fix:** name a serializer that does what you need. To search or sort by a changed value, add a computed field that holds it.

## Operations

`@operation static name = { … }` declares an operation as data.

### `operation-form`

A declaration is an object literal on a static property. Its values are literals, class names, `params(…)`, `actor()`, `instance(…)`, `realmConfig(…)`, `card(…)`, `linkTo(…)` and the `bxl` tag, all imported from `@cardstack/base/operations`. Where a class name goes, `() => Name` works too, and an operation needs it to name its own class or one declared later in the module. It may use a constant that the module declares above it, if that constant's value follows the same rules. Any other call or expression is rejected.

**Allowed**

```ts
import {
  operation,
  params,
  type OperationDeclaration,
} from '@cardstack/base/operations';

export class Ticket extends CardDef {
  @field status = contains(StringField);

  @operation static setStatus = {
    base: 'transform',
    params: { status: StringField },
    set: { status: params('status') },
  } satisfies OperationDeclaration;

  @operation static withStatus = {
    base: 'query',
    params: { status: StringField },
    query: { filter: { on: () => Ticket, eq: { status: params('status') } } },
  } satisfies OperationDeclaration;
}
```

**Rejected**

```ts
import {
  operation,
  type OperationDeclaration,
} from '@cardstack/base/operations';
import { defaultStatus } from './defaults';

export class Ticket extends CardDef {
  @field status = contains(StringField);

  @operation static reset = {
    base: 'transform',
    set: { status: defaultStatus() },
  } satisfies OperationDeclaration;
}
```

**Fix:** write the value out, or take it as a parameter.
