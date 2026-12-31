# Golden Card Anatomy

Eight repeatable craft patterns that separate production-grade, white-label Boxel cards from brittle prototypes.

## 1. Push Domain Concepts Down Into a Shared Realm `FieldDef` Library

Instead of repeating bare `StringField` / `NumberField` + inline formatting across cards, define cohesive domain `FieldDef`s in a shared module (e.g. `fields.gts`) with their own `atom` and `embedded` formats:

- Money pairs → `AmountWithCurrency` (or a domain currency `FieldDef`)
- Constrained sets (`status`, `priority`, `severity`) → `enumField(StringField, { options: [...] })`
- Structured rows (log lines, signatures, SLA windows, contact details) → dedicated `FieldDef` subclasses

Cards then compose `<@fields.status @format='atom' />` and `<@fields.receipt @format='embedded' />` instead of hand-formatting raw strings.

## 2. True White-Label Theming — Never Shadow Contract Tokens

Consume Theme Contract tokens (`--background`, `--card`, `--card-foreground`, `--foreground`, `--muted`, `--muted-foreground`, `--primary`, `--primary-foreground`, `--border`, `--*-ink`, `--font-sans`, `--font-mono`, `--boxel-sp-*`, `--radius`).

- **Never reassign contract tokens inside `<style scoped>`** (e.g. `--background: oklch(...)`, `--primary: ...`). Redefining them overrides the active `Theme` or `BrandGuide` and breaks dark mode and white-labeling.
- **For soft tinted badges, halos, or highlights**, derive them from contract tokens with `color-mix` instead of `#hex`:
  ```css
  .live-dot {
    background: var(--success);
    box-shadow: 0 0 0 3px color-mix(in oklab, var(--success) 22%, transparent);
  }
  ```
- **When using realm-custom or `--brand-*` variables**, always provide a Theme Contract fallback: `var(--brand-accent, var(--primary))`, never a bare variable or `#hex` fallback.
- **When an operation mints a child card**, inherit the parent's theme via `cardTheme` if the child carries no theme of its own.

## 3. Named Container Queries + Fluid Container Units (`cqi` / `cqmin`)

Design `isolated`, `fitted`, and `embedded` views around **container queries** — **never** viewport `@media (max-width: ...)` rules, because cards live inside narrow panels, grids, and embeds regardless of browser window width. Shed secondary metadata cleanly instead of clipping:

```css
.fit {
  padding: clamp(var(--boxel-sp-2xs), 3cqmin, var(--boxel-sp-sm));
  overflow: hidden;
}
@container fitted-card (height < 48px) {
  .meta { display: none; }
}
@container embedded-card (width < 420px) {
  .row { flex-direction: column; align-items: flex-start; }
}
```

Use `<FittedCard>` from `@cardstack/boxel-ui/components` whenever the standard eyebrow/title/subtitle/meta/footer tile fits; reach for custom `@container` + `cqi`/`cqmin` when the tile has bespoke visual density.

## 4. Zero-`:deep()` Composition Across Card Boundaries

Two clean patterns remove `:deep()` completely:

- **Plural-field grids:** Loop `{{#each @fields.items as |Item|}}<Item @format='embedded' />{{/each}}` instead of `<@fields.items />` + `:deep(> .plural-field) { display: contents; }`.
- **Parent-to-child display hooks:** Expose an opt-in custom property with a default (`display: var(--entry-when, block);`) so parent surfaces toggle child details through CSS inheritance rather than piercing shadow/scoped selectors.

## 5. Complete Policy-Aware `@operation` UX

A production operation card wires the full lifecycle, not just the `@operation` declaration:

1. Declare with `satisfies OperationDeclaration` (using `bxl` `assert` + `transformations` or `callApi` with `{{apiKey}}` / `{{userKey}}` slots — never storing secrets in card fields).
2. Gate controls with `@context?.canInvoke?.('opName', @model) === false` (hiding only on a definite `false`, since `undefined` means not resolved yet).
3. Inside `embedded` rows, stop click propagation (`event.stopPropagation()`) on control wrappers so clicking an action button does not also open the card.
4. Pass `@busy={{this.busy}}` to Pret UI `<Button>` and render caught `OperationsError` messages in an accessible `<p role='alert'>`.

## 6. Lean One-Way Relations & `<@context.searchResultsComponent>`

- Store parent links one way (`@field parent = linksTo(() => Document)`), never mirrored child arrays that drift out of sync.
- Query collections through `<@context.searchResultsComponent @query={{this.query}}>` with `searchEntryWireQueryFromQuery` (and `htmlQuery: { eq: { format: 'fitted' } }` when rendering tiles) instead of legacy `getCards(...)`.
- Lazy-load heavy sibling modules on user action rather than importing 200 KB editors at module top level.

## 7. Intentional Multi-Format Density Tiers

Treat each format as a distinct surface rather than scaling down `isolated`:

- **`isolated`**: Full reading/action workspace (wrap Markdown fields in Pret UI `<Prose>`).
- **`embedded`**: Single scannable row with `min-width: 0` + `text-overflow: ellipsis` on titles so linked lists stay crisp.
- **`fitted`**: Compact tile (`<FittedCard>` or `@container fitted-card`) leading with status + name + key figure.
- **`atom`**: Minimal inline reference (`<@fields.cardTitle />`).

## 8. Pret UI First & Real Controls Only

Reach for [`pretui-quick-card.md`](pretui-quick-card.md) (`Button`, `Chip`, `Avatar`, `Stat`, `Prose`, `Tabs`, `Select`, `EmptyState`, `Alert`, `Dialog`) before writing raw HTML controls — and never render non-interactive mock `<span>Save</span>` or hover-only `<Button>` chrome.
