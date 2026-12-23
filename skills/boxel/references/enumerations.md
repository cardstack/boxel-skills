## Enum Field Essentials

**CRITICAL Import Syntax:**
```gts
import enumField from '@cardstack/base/enum'; // Default import, not { enumField }
```

**Quick Start:**
```gts
const StatusField = enumField(StringField, { options: ['Open', 'Closed'] });
@field status = contains(StatusField);
```

**Template:** `<@fields.status />` renders a BoxelSelect in edit mode.

**Exporting it:** an exported definition made by a call needs `markDefinition`, and an unexported one must not have it:
```gts
import { markDefinition } from '@cardstack/base/mark-definition';
export const StatusField = markDefinition(enumField(StringField, { options: ['Open', 'Closed'] }));
```
See "Exported definitions made by a call" below.

**Rich options with labels/icons:**
```gts
enumField(StringField, { 
  options: [
    { value: 'high', label: 'High Priority', icon: ArrowUpIcon },
    { value: 'low', label: 'Low Priority', icon: ArrowDownIcon }
  ]
})
```

**Key helpers:**
- `enumValues(card, 'fieldName')` → array of primitive values
- `enumOptions(card, 'fieldName')` → normalized `{ value, label, icon? }`

<!--more-->

# Enum Fields

## Purpose

Use `enumField(BaseField, { options })` to create a `FieldDef` with constrained values and a default dropdown editor. Works with primitive bases (e.g., `StringField`, `NumberField`).

## Import Syntax

**CRITICAL:** Use default import, not destructured import:

```gts
// ✅ CORRECT
import enumField from '@cardstack/base/enum';

// ❌ WRONG
import { enumField } from '@cardstack/base/enum';
```

## Quick Start

**Define:**
```gts
const StatusField = enumField(StringField, { options: ['Open', 'Closed'] });
```

**Use:**
```gts
@field status = contains(StatusField);
```

**Template:**
```hbs
<@fields.status /> {{! Renders a BoxelSelect in edit mode }}
```

## Exported definitions made by a call

A card or field definition gets its identity from the module that exports it. A class written in the module carries it in its body. A definition the module gets by calling a function has no body to carry it, so the compiler tags it only when the exported value is wrapped in `markDefinition`:

```gts
import enumField from '@cardstack/base/enum';
import StringField from '@cardstack/base/string';
import { markDefinition } from '@cardstack/base/mark-definition';

export const StatusField = markDefinition(
  enumField(StringField, { options: ['Open', 'Closed'] }),
);
```

- **Call `enumField` itself, not a function that returns a class.** A definition built by any other function, such as the catalog's `statusField` or a factory of your own, is rejected (`class-factory` in [`card-definition-syntax`](../../card-definition-syntax/SKILL.md)). Write an `enumField(…)` or a class for each field. To share an editor between fields, see pattern `organize-atomic-field-factory`.
- **Wrap every exported `enumField(…)`.** Exporting it another way still needs the wrap on the `const`: `const StatusField = markDefinition(enumField(...)); export { StatusField };`. A default export takes it directly: `export default markDefinition(enumField(...));`.
- **Never wrap one that isn't exported.** `const StatusField = enumField(...)` used only in its own module stays as it is: the compiler rejects a `markDefinition` that isn't the value of an exported binding or the default export.
- **Import it by exactly `'@cardstack/base/mark-definition'`.** Another spelling of the base realm is a compile error.

An exported definition left unwrapped compiles, but it has no identity of its own. A card definition made that way can't serialize or deserialize an instance: the error says "`<Class>` has no identity", naming the class the call returned rather than the export (an unnamed class reads "an anonymous class"). A primitive field like an `enumField` still saves and loads inside a card that uses it, so nothing on screen shows the gap. Wrap it anyway.

## Rich Options (Labels/Icons)

```gts
enumField(StringField, { 
  options: [
    { value: 'high', label: 'High', icon: ArrowUpIcon },
    { value: 'medium', label: 'Medium', icon: MinusIcon },
    { value: 'low', label: 'Low', icon: ArrowDownIcon }
  ]
})
```

Editor shows labels/icons; stored value is the primitive `value`.

## Dynamic Options

**Provide a function:**
```gts
enumField(StringField, { 
  options: function() { 
    return this.someList; 
  }
})
```

**Per-usage override:**
```gts
contains(Field, { 
  configuration: enumConfig(function() { 
    return { options: this.someList }; 
  })
})
```

**Note:** `this` is the containing card or field

## Helpers

**enumValues** - Get array of primitive values:
```gts
enumValues(card, 'enumFieldName') // → ['High', 'Medium', 'Low']
```

**enumOptions** - Get normalized option objects:
```gts
enumOptions(card, 'enumFieldName') // → [{ value, label, icon? }, ...]
```

## Null Handling

If current value is `null` and `null` isn't in options, placeholder uses `unsetLabel` or "Choose…".

To make `null` selectable:
```gts
{ value: null, label: 'None' }
```

## Limitations

- **Compound field values:** Not yet supported
- **Card values:** Not yet supported

## Validation and Behavior

- Duplicate values throw during option normalization
- Query and serialization follow the base field
- Enum wrapping does not change data shape

## Minimal Example

**Define:**
```gts
import enumField from '@cardstack/base/enum';
const Priority = enumField(StringField, { options: ['High', 'Medium', 'Low'] });
```

**Use:**
```gts
class Task extends CardDef { 
  @field priority = contains(Priority); 
}
```

**Template:**
```hbs
<@fields.priority />
{{enumValues @model 'priority'}} {{! ['High','Medium','Low'] }}
```

## Factory vs Usage (Clarity)

**Factory defaults:**
```gts
enumField(Base, { options }) // For simple/static defaults
```

**Usage overrides:**
```gts
contains(Field, { 
  configuration: enumConfig(function() { 
    return { options }; 
  })
}) // For per-instance behavior
```

Both resolve to `@configuration.enum.options` for templates/formats.

## Callback Context

`enumField` options functions and `enumConfig` usage callbacks receive the containing instance as `this`.

**Prefer `function() { ... }` (not arrow)** to ensure `this` is bound to the parent instance.

**Guidance:** Keep callbacks side-effect free; derive options synchronously from `this`.

## Complete Example

```gts
import { CardDef, field, contains } from '@cardstack/base/card-api';
import StringField from '@cardstack/base/string';
import enumField from '@cardstack/base/enum';
import ArrowUpIcon from '@cardstack/boxel-icons/arrow-up';
import ArrowDownIcon from '@cardstack/boxel-icons/arrow-down';

const PriorityField = enumField(StringField, {
  options: [
    { value: 'high', label: 'High Priority', icon: ArrowUpIcon },
    { value: 'medium', label: 'Medium Priority' },
    { value: 'low', label: 'Low Priority', icon: ArrowDownIcon }
  ]
});

export class Task extends CardDef {
  static displayName = 'Task';
  // The task's name is cardInfo.name; templates render it as <@fields.cardTitle />.
  @field priority = contains(PriorityField);
}
```

## Rendering enums as labels / icons / styled pills

The default `<@fields.priority />` renders a `BoxelSelect` (editable). When you just want to **display** the chosen value as a labeled chip / icon / colored pill — including from `embedded` and `fitted` templates — you need a value-to-label map. Several built-in helpers exist:

### Read the structured option for the current value

```gts
import enumField, { enumOptions } from '@cardstack/base/enum';

// In a Component getter:
get currentPriorityLabel() {
  const opts = enumOptions(this.args.model, 'priority');
  const current = opts.find(o => o.value === this.args.model.priority);
  return current?.label ?? this.args.model.priority;
}
```

### The const-map pattern (compact, no helper call per render)

When the labels never change at runtime, a module-level const map is cheaper than calling `enumOptions` each render:

```gts
const PRIORITY_LABELS: Record<string, string> = {
  high: 'High',
  medium: 'Medium',
  low: 'Low',
};

const PRIORITY_ICONS: Record<string, ComponentLike> = {
  high: ArrowUpIcon,
  medium: MinusIcon,
  low: ArrowDownIcon,
};

// In the template:
<template>
  <span class='priority-pill {{@model.priority}}'>
    {{#let (get PRIORITY_ICONS @model.priority) as |Icon|}}
      {{#if Icon}}<Icon class='priority-icon' />{{/if}}
    {{/let}}
    {{get PRIORITY_LABELS @model.priority}}
  </span>
</template>
```

### Color-code via theme tokens, not hard-coded colors

When status pills need distinct colors per value, map each value onto one of the contract's status fills (`--success`, `--warning`, `--info`, `--attention`, `--destructive`) or a neutral surface, each paired with its own `-foreground`, rather than inlining colors or inventing tokens in `<style scoped>`:

```css
.status-pill.todo  { background-color: var(--muted);   color: var(--foreground); }
.status-pill.doing { background-color: var(--info);    color: var(--info-foreground); }
.status-pill.done  { background-color: var(--success); color: var(--success-foreground); }
```

For a status or tag value with no icon, Pret UI `Chip` (`@cardstack/pretui/components/chip`) derives fill, ink, and hairline from one hue, so the map holds hues instead of classes: `<Chip @label={{get STATUS_LABELS @model.status}} @hue={{get STATUS_HUES @model.status}} />` with `STATUS_HUES = { done: 'var(--success)', … }`. Chip has no icon slot; keep the hand-rolled pill above when the value needs one.

A status *word* on a neutral surface (no pill) takes the hue's ink token instead: `color: var(--success-ink)`. Both forms follow the Theme, so the per-status palette stays swappable. Tokens outside the contract (`--status-todo-bg`) have no default and no boundary reset, so they paint nothing under any theme that does not define them.

### Common mistake — ladder of `{{#if (eq …)}}`

```hbs
{{!-- ❌ Avoid this — gets unreadable with 4+ options and locks logic in the template --}}
{{#if (eq @model.priority 'high')}}<HighIcon />High
{{else if (eq @model.priority 'medium')}}<MediumIcon />Medium
{{else}}<LowIcon />Low
{{/if}}
```

Use the const-map or `enumOptions` pattern instead.