---
validated: source-proven
---

# organize-atomic-field-factory — Option fields that share one editor

**What this gives you:** A function `optionEditor({ name, options, view })` that builds the edit component for a field with a fixed list of options, as a dropdown or as radio buttons. Each field is a short class of its own that uses it.

**When to use:** You have several option fields (`Status`, `Priority`, `Department`) that need an editor `enumField` doesn't give you, such as radio buttons. When a dropdown is enough, you don't need this pattern: write `enumField(StringField, { options: [...] })` for each field and stop there.

**The insight:** Share the editor, not the class. The realm server reads a definition without running it, so a field class that a function returns is rejected (`class-factory` in [`card-definition-syntax`](../../../card-definition-syntax/SKILL.md)). A template is ordinary JavaScript, so a function may build the component you assign to `static edit`.

**Recipe shape:**

```ts
export class StatusField extends StringField {
  static displayName = 'Status';
  static edit = optionEditor({ name: 'Status', options: ['todo', 'doing', 'done'] });
}

export class PriorityField extends StringField {
  static displayName = 'Priority';
  static edit = optionEditor({ name: 'Priority', options: ['P0', 'P1', 'P2'], view: 'radio' });
}
```

Each field serializes as a plain string.

**Gotchas:**
- Write `static displayName` as a string in each class. A value passed in from a function is rejected (`non-literal-display-name`).
- A class needs no `markDefinition`. That is only for an exported `enumField(…)` call.
- For options that depend on the card, use `enumField` with a function or `enumConfig` — see `boxel/references/enumerations.md`.

**Source:** adapted from catalog-realm `utils/create-option-select.gts:15-97`, which returns the whole class.

**See also:** `organize-variant-field-dispatcher` (for when variants differ in more than option list), `boxel/references/enumerations.md` (for `enumField` with rich/dynamic options).
