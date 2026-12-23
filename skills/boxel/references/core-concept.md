## Foundational Concepts

### The Boxel Universe

Boxel is a composable card-based system where information lives in self-contained, reusable units. Each card knows how to display itself, connect to others, and transform its appearance based on context.

- **Card:** The central unit of information and display
  - **Definition (`CardDef` in `.gts`):** Defines the structure (fields) and presentation (templates) of a card type
  - **Instance (`.json`):** Represents specific data conforming to a Card Definition

- **Field:** Building blocks within a Card
  - **Base Types:** System-provided fields (StringField, NumberField, etc.)
  - **Custom Fields (`FieldDef`):** Reusable composite field types you define

- **File (`FileDef` in `.gts`):** A card-like way of interacting with images, documents, and other assets stored in the realm
  - **Instances:** Actual files (`.png`, `.md`, `.csv`, etc.) indexed automatically with metadata extracted
  - **Subtypes:** `ImageDef`, `PngDef`, `MarkdownDef`, `CsvFileDef`, and others for specific formats
  - **Referenced with `linksTo`**, never `contains` — FileDef instances have their own identity like cards

- **Realm/Workspace:** Your project's root directory. All imports and paths are relative to this context

- **Formats:** Different visual representations of the same card:
  - `isolated`: Full detailed view (should be scrollable for long content)
  - `embedded`: Compact view for inclusion in other cards
  - `fitted`: **🚨 ESSENTIAL** - Fixed dimensions for grids/galleries/dashboards (parent sets both width AND height)
  - `atom`: Minimal inline representation
  - `edit`: Form for data modification (default provided, override only if needed)
  - `markdown`: Text-only Boxel Flavored Markdown representation (default HTML-to-markdown fallback provided — override only when the fallback produces poor output). See `boxel-markdown-format` and `boxel-flavored-markdown` skills.

**🔴 CRITICAL:** Modern Boxel cards require ALL THREE display formats: isolated, embedded, AND fitted. Missing custom fitted format will fallback to basic fitted view that won't look very nice or have enough info to show in grids, choosers, galleries, or dashboards.

## Decision Trees

**Data Structure Choice:**

```
Needs own identity? → CardDef with linksTo
Referenced from multiple places? → CardDef with linksTo
Referencing a file (image, doc, etc.)? → FileDef subtype with linksTo
A card showing many others? → linksToMany if it owns the set; a query if it shows everything of that type in the realm
Just compound data? → FieldDef with contains
```

**Field Extension Choice:**

```
Want to customize a base field? → import BaseField, extend it
Creating new field type? → extends FieldDef directly
Adding to existing field? → extends BaseFieldName
```

**Value Setup:**

```
Computed from other fields? → computeVia with a BXL formula, bxl`…`
Depends on now or the viewer? → component getter, never a field
User-editable with default? → Field literal or computeVia
Simple one-time value? → Field literal
```

**Circular Dependencies?**

```
Use arrow function: () => Type
```

## ✅ Quick Mental Check Before Every Field

Ask yourself: "Does this type extend CardDef or FieldDef?"

- Extends **CardDef** → MUST use `linksTo` or `linksToMany`
- Extends **FieldDef** → MUST use `contains` or `containsMany`
- **No exceptions!**

For computed fields, ask: "Am I keeping this simple and unidirectional?"

- Only reference base fields, never self-reference
- No circular dependencies between computed fields
- Give a link or value that may be missing a fallback with `//`
- If it feels complex, simplify it!

### Computed field shapes (use the right one)

Boxel has **two distinct "computed" mechanisms**, with very different capabilities. Picking the wrong one is the most common source of wasted iteration cycles.

#### 1. `computeVia` — a BXL formula

```gts
import { bxl } from '@cardstack/bxl';

@field totalCost = contains(NumberField, {
  computeVia: bxl`SUM([Ingredients[].Subtotal])`,
});
```

Write the formula in BXL, never as a JavaScript function: the realm server reads a definition without running it, and rejects a function there (`js-compute` in [`card-definition-syntax`](../../card-definition-syntax/SKILL.md)). A field's name is written in PascalCase, so `Subtotal` reads `subtotal`. [`bxl-authoring`](../../bxl-authoring/SKILL.md) covers the language and its traps.

What it can do:
- Read the card's other fields
- Return a string, number, boolean, date, an array of those, or a compound field (`{ as: SomeField }`)
- Walk through `linksTo`/`linksToMany` chains: `Manager.Name // "Unassigned"`. A missing link reads as `null`
- Return a card that a link already holds, as `CardInfo.Theme // Project.CardTheme` does

What it **cannot** do:
- Search for cards (use a `query`-backed link for that — see #2 below), fetch, or do any I/O
- Call a JavaScript function, or a Glimmer template helper like `formatDateTime`
- Read "now" or who is looking: `TODAY()` and `NOW()` are refused

A value that is only displayed doesn't need a field. Compute it in a component getter or the template, where any JavaScript is fine.

#### 2. `linksTo` / `linksToMany` with `query:` — canonical query-backed relationships

This IS the supported way to compute card relationships. The field resolves by running its search when the owner card is loaded, and re-resolves when a realm event reports a matching card changed.

```gts
// Single card from a query (linksTo — first matching result or null)
@field featuredFriend = linksTo(Friend, {
  query: {
    filter: { contains: { firstName: '$this.nameFilter' } },
  },
});

// Many cards from a query (linksToMany — all matching results)
@field matchingFriends = linksToMany(Friend, {
  query: {
    filter: { contains: { firstName: '$this.nameFilter' } },
    sort: [{ by: 'firstName', direction: '$this.sortDirection' }],
    page: { size: '$this.pageSize' },
    realm: '$REALM',
  },
});
```

Notes on this form:
- `$this.fieldName` placeholders pull from other fields on the host card.
- `$REALM` resolves to the host card's realm URL.
- Works inside `FieldDef` too — see `nested-query-field-playground.gts` for the FieldDef-wrapped variant.
- Render via `@fields.matchingFriends` (correct chrome) or read values from `@model.matchingFriends` (an array of Friend instances).
- The implicit `type` filter is merged at execution — you don't have to repeat the `on:` clause when querying the same type as the field's target.

This is **schema-level** and resolves against the index, so it reflects any card matching the query rather than a hand-listed set. It is live on a loaded card — but a card the query merely matched is not a dependency of the card holding the query, so the **indexed** document and the prerendered HTML built from it are not refreshed when matching cards change. See `query-systems.md` for what that means for a rollup.

#### When to use which

| Need | Use |
|---|---|
| Aggregate a number/string/bool from other fields | `computeVia` |
| Walk a relationship to read its primitive fields | `computeVia` |
| Pick one card or many from a Query, resolved when the card loads | `linksTo` / `linksToMany` with `query:` |
| Live-tracked search inside a Component | `this.args.context?.getCards(this, () => query, () => realms, { isLive: true })` (see `automate-linked-to-me-lookup`). Returns a SearchResource with `.instances`. |

**⚠️ `getCards` is NOT a free import.** It's exported only as a *type* from `card-api`. Importing `{ getCards }` as a value compiles cleanly and then crashes at runtime with `getCards is not a function`. The host injects the working function via `this.args.context.getCards`.

**⚠️ What it returns is a resource, not a promise.** Hold it as a class field and read `.instances` / `.isLoading` from the template or a getter. Never `await` it, `.then` it, copy `.instances` into a `@tracked` field, or poll it until it looks done — each of those freezes a snapshot and throws away the loading and error state. Same for `getCard` and `getCardCollection`. See pattern `resource-consume-from-context`.

#### Common traps

- **A JavaScript getter that reads a relationship can throw if the link is broken.** `this.foo.bar` crashes when `foo` is missing, so use `?.` everywhere. A formula reads the same path as `null`.
- **`formatDateTime` and other template helpers do NOT work in `computeVia`.** Format inside templates. See `date-math.md`.
- **Don't stub a query-backed computed.** If you need a count of linked tasks on a loaded card, declare `@field tasks = linksToMany(Task, { query: ... })` and read `@model.tasks.length` — don't create a `computeVia` that hard-returns 0. That length counts one page of results and is current only on a loaded card; when the number has to be right in the indexed document, hold the links explicitly instead. See `query-systems.md`.

**Source:** Boxel monorepo `packages/experiments-realm/query-field-playground.gts` (single-level), `packages/experiments-realm/nested-query-field-playground.gts` (inside a FieldDef).

#### Cost: a computed field is recomputed often

A formula keeps its result only until the current microtask ends ([`bxl-authoring`](../../bxl-authoring/SKILL.md) §10), so repeated reads in one synchronous pass share a result and any later read runs the formula again. Don't count on that cache when you render a list. Rows drawn through `@fields` find their value by re-reading the parent field, so `{{#each @fields.days as |Day|}}` (or `<@fields.days />`) over a **computed** list can run the whole computation again for its rows. When it does, render cost grows with the square of the list: it passes every test on sample data, then slows as real data accumulates until the card's render times out and it drops out of the index.

Looping `@fields` is right for stored and linked fields. For a derived list, fold once per render:

- Put the derivation in a plain module function that returns plain objects; build any `Intl` formatter it uses once, at module scope — a formatter built per row piles up memory the GC does not count (Cardinal Rule 18).
- Call it from a `@cached` component getter and loop the plain result. Counters read the same getter, never the computed list.
- Keep a computed field only if the card's JSON or search needs the list, and write it as a formula.
- A card whose isolated view is expensive also needs its own `static markdown`, or the default markdown renders that view a second time (see `boxel-markdown-format`).

```gts
import { cached } from '@glimmer/tracking';

const dayLabel = new Intl.DateTimeFormat('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
const pad = (n: number) => String(n).padStart(2, '0');
const dayKey = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; // YYYY-MM-DD, local

// One plain fold: stored entries in, plain rows out
function foldDays(entries: Entry[] = []) {
  let days = new Map<string, { label: string; hours: number }>();
  for (let e of entries) {
    if (!e?.date) continue;
    let day = days.get(dayKey(e.date)) ?? { label: dayLabel.format(e.date), hours: 0 };
    day.hours += e.hours ?? 0;
    days.set(dayKey(e.date), day);
  }
  return [...days.values()];
}

class Isolated extends Component<typeof Timesheet> {
  // ❌ {{#each @fields.days as |Day|}} over a computed `days` can re-fold per row
  @cached get days() { return foldDays(this.args.model?.entries); } // ✅ once per render
  <template>
    <p>{{this.days.length}} days</p>
    <ul>{{#each this.days as |day|}}<li>{{day.label}}: {{day.hours}} h</li>{{/each}}</ul>
  </template>
}
```

`Entry` is a FieldDef with `date = contains(DateField)` and `hours = contains(NumberField)`; `entries` is a stored `containsMany(Entry)` on `Timesheet`.

### Mutating model fields from a non-edit Component

A common temptation: in an `isolated` template you want a "Mark mastered" button that writes `masteredAt = new Date()` on the model. Doing this with `(this.args.model as any).masteredAt = ...` is a workaround that bypasses the host's save lifecycle — the field appears to update in-memory but isn't persisted, isn't validated, doesn't emit change events, and may be silently overwritten on the next index.

**What to do instead:**

- **Treat `args.model` as read-only outside the `edit` format.** The host's edit-format renderer is the official mutation surface — that's why it exists.
- **For interactive UI** (study sessions, timers, kanban drag), keep local UI state in `@tracked` properties on the Component. The card's persisted state stays untouched; the Component manages the session.
- **To persist a mutation from a non-edit Component**, use a Command. Define a Command that takes the value and calls the realm's save API, then invoke it from the action handler. `SaveCardCommand` is the canonical surface — see `boxel/references/command-development.md`.

If you find yourself reaching for `(model as any)`, that's a sign the workflow should go through a Command or through the edit format, not through ad-hoc mutation.

## Foundation Quick Reference

**Data Structure Choice:**

- Needs own identity? → `CardDef` with `linksTo`
- Referenced from multiple places? → `CardDef` with `linksTo`
- Just compound data? → `FieldDef` with `contains`

**Formats (what they are):**

- `isolated` - Full detailed view (scrollable)
- `embedded` - Compact for inclusion in other cards
- `fitted` - Fixed dimensions for grids/galleries
- `atom` - Minimal inline representation
- `edit` - Form for data modification
- `markdown` - BFM text representation (default fallback provided; opt-in override)

**Every CardDef inherits:**

- `cardTitle`, `cardDescription`, `cardThumbnailURL`

### Inherited Fields, CardInfo, and Theme (canonical, verified against `packages/base/card-api.gts`)

This is the single most useful piece of Boxel knowledge — most "this card looks wrong" or "the title is blank" problems trace back to misuse here.

#### What every CardDef inherits (from `card-api.gts:2884–2929`)

```gts
@field id           = contains(ReadOnlyField);
@field cardInfo     = contains(CardInfoField);
@field cardTitle    = contains(StringField,        { computeVia: <cardInfo.name fallback>     });
@field cardDescription = contains(StringField,     { computeVia: <cardInfo.summary>           });
@field cardTheme    = linksTo(() => Theme,         { computeVia: <cardInfo.theme>             });
@field cardThumbnailURL = contains(MaybeBase64Field,{ computeVia: <cardInfo.cardThumbnailURL, then the linked thumbnail> });
```

#### The CardInfo field (where the user actually edits)

```gts
// card-api.gts:2874
export class CardInfoField extends FieldDef {
  static displayName = 'Card Info';
  @field name             = contains(StringField);
  @field summary          = contains(StringField);
  @field cardThumbnail    = linksTo(() => ImageDef);          // preferred (new)
  @field cardThumbnailURL = contains(MaybeBase64Field);       // legacy — keep for back-compat
  @field theme            = linksTo(() => Theme);             // ← the theme link
  @field notes            = contains(MarkdownField);
}
```

The user opens edit mode → sets `cardInfo.name`, `cardInfo.summary`, picks a `cardInfo.theme`, adds notes. UIs read the computed pass-throughs (`cardTitle`, `cardDescription`, `cardTheme`).

#### Default cardTitle: `cardInfo.name` || `Untitled <DisplayName>`

As a BXL formula, the base computation is:

```
IF(LEN(TRIM(CardInfo.Name)) > 0, CardInfo.Name, "Untitled " & cardDisplayName())
```

#### Override `cardTitle` to compute from a primary field (canonical pattern)

When your card has a natural identifier field (`headline`, `firstName + lastName`, `email`, etc.), override `cardTitle` to fall back to that field. Read `cardInfo.name` first, as the base cards and the catalog do (recommended, not required; see the table).

```gts
import { bxl } from '@cardstack/bxl';

// ✅ Canonical — respects cardInfo.name, then primary field, then default
@field cardTitle = contains(StringField, {
  computeVia: bxl`IF(LEN(TRIM(CardInfo.Name)) > 0, CardInfo.Name, IF(LEN(TRIM(Headline)) > 0, TRIM(Headline), "Untitled " & cardDisplayName()))`,
});
```

Write the override in BXL. `cardDisplayName()` gives the type's display name, where JavaScript would read `this.constructor.displayName`, and a subclass's own `displayName` still wins. [`bxl-authoring`](../../bxl-authoring/SKILL.md) §12 lists the other card inputs a formula can read (metadata, URLs, number formatting) and their traps.

Real catalog patterns, plus the one to avoid unless you mean it:

| Form | Example | Use when |
|---|---|---|
| `cardInfo.name` first → primary field → `Untitled` | `BlogPost`, *recommended default* | Card has both a user-editable identity AND a meaningful primary field. |
| `IF(LEN(TRIM(CardInfo.Name)) > 0, CardInfo.Name, cardDisplayName())` | `WineBottle`, `WineCellar` | Card has no obvious primary field; rely on user input. |
| Primary field → `Untitled` | — | The title must always come from the field; the Name input then does nothing. |
| Fixed title | `` bxl`"Blackjack"` `` | Card is conceptually singleton — the title is fixed. |

#### Same idea for `cardDescription`

Default just passes through `cardInfo.summary`. Override when description is computable:

```gts
@field cardDescription = contains(StringField, {
  computeVia: bxl`IF(LEN(TRIM(CardInfo.Summary)) > 0, CardInfo.Summary, TEXTJOIN(" · ", TRUE, IF(TotalMinutes > 0, TotalMinutes & " min", ""), IF(Servings > 0, Servings & " servings", "")))`,
});
```

#### Theme: `cardTheme` is computed; `cardInfo.theme` is an override

The host renders against `this.cardTheme`. The base card's `cardTheme` just passes through `cardInfo.theme`.

Boxel's default token values come from `theme.css` and need no Theme card; only a utility card should rely on them alone. To give a card its Theme, there are two ways to install it — pick whichever fits the schema:

**(A) Per-instance assignment via `cardInfo.theme`.** The user (or your seed JSON) links a Theme on the instance. The default computeVia picks it up. Simplest case — covers most card types without a natural parent to inherit from.

**(B) Computed `cardTheme` on the CardDef.** Override the computeVia to derive a theme from somewhere else:

```gts
// Task inherits its Project's theme. A theme the user pinned on this
// instance wins; otherwise the linked Project's theme applies.
@field cardTheme = linksTo(() => Theme, {
  computeVia: bxl`CardInfo.Theme // Project.CardTheme`,
});

// Or query for a "default" Theme in the realm
@field cardTheme = linksTo(() => Theme, {
  query: { filter: { eq: { isDefault: true } } },
});
```

Other valid sources for a computed `cardTheme`: any linked card's theme, a choice between links the card holds, or a query by tag or category.

**When `cardInfo.theme` IS set on an instance, it acts as an override** of whatever the CardDef's computed `cardTheme` would have returned. That's the right way to read the cardInfo-theme relationship — it's not "the only way to install a theme", it's "the per-instance escape hatch over the computed default".

**Practical implications for seed/instance JSON:**

- Cards that have a custom computed `cardTheme` (e.g. a Task inheriting from its Project) don't need `relationships["cardInfo.theme"]` on every instance — the computeVia handles it.
- Cards that rely on the default computeVia (`cardTheme = cardInfo.theme`) need the relationship only to install a specific Theme. Without it, no Theme card installs and `theme.css` supplies Boxel's defaults.
- `attributes.cardInfo` should still be present so the user can later add notes, name, or override the theme — but its absence isn't fatal when a computed `cardTheme` resolves.

JSON shape for the per-instance link (when used):
```json
"relationships": {
  "cardInfo.theme": {
    "links": { "self": "../Theme/modern-magazine" }
  }
}
```
Note: the relationship key includes the dot — `"cardInfo.theme"`, not `"theme"`.

#### Relationship path resolution — every `links.self` MUST have a prefix

The value of `links.self` in any instance relationship is a URL, not a "path". The Boxel loader recognizes exactly three forms:

| Form | Example | Resolves to |
|---|---|---|
| Relative descent | `"./BrandGuide/north-branch-brand-guide"` | sibling/descendant of the instance file |
| Relative ascent | `"../BrandGuide/north-branch-brand-guide"` | up from the instance, then into folder |
| Absolute URL | `"https://realms.example.com/<realm>/BrandGuide/north-branch-brand-guide"` | exactly that location |

A **bare path with no prefix** like `"BrandGuide/north-branch-brand-guide"` is treated by the loader as an **npm-style package specifier**, not a relative path. Boxel checks the realm's prefix-mapping table (almost always empty), finds no match, and throws:

```
Cannot resolve bare package specifier "BrandGuide/north-branch-brand-guide"
— no matching prefix mapping registered
    at LinksTo.deserialize (...)
```

The instance never indexes. Lint doesn't catch it.

**Where this bites:** root-level instances (e.g. `north-branch-home.json` at the realm root). Subfolder instances naturally use `../` because they're navigating up from `Style/inset-shaker.json` → root → `BrandGuide/`. Root-level instances have no `..` to use and the obvious-looking `"BrandGuide/..."` fails. Always use `"./BrandGuide/..."` for root-level instances.

#### `adoptsFrom.module` — URL of the .gts, NOT including the export name

```json
"meta": {
  "adoptsFrom": {
    "module": "@cardstack/base/brand-guide",   ← no `/default`
    "name": "default"                                       ← the export name lives here
  }
}
```

The `module` field is the specifier the realm-server resolves. The `name` field is the named export within that module. For `export default class Foo`, `name` is `"default"`. For `export class Foo`, `name` is `"Foo"`. Conflating them — `"module": "@cardstack/base/brand-guide/default"` — turns the export name into a non-existent path segment and the module fails to resolve.

#### Theme card structure

`@cardstack/base/theme` is the root Theme class. The current base realm layers richer theme cards on top:

- `StructuredTheme` (`@cardstack/base/structured-theme`) adds structured `rootVariables`, `darkModeVariables`, `typography`, and `version`, then computes `cssVariables`.
- `StyleReference` (`@cardstack/base/style-reference`) adds `styleName`, `visualDNA`, `inspirations`, and `wallpaperImages`.
- `DetailedStyleReference` (`@cardstack/base/detailed-style-reference`) adds long-form style guidance for palette, typography, composition, motion, component vocabulary, voice, technical specs, quality standards, and design mindset.
- `BrandGuide` (`@cardstack/base/brand-guide`) adds `brandColorPalette`, `functionalPalette`, `typography`, and `markUsage` for logo/mark material.

Both minimal raw-CSS Themes and rich structured themes can work. Prefer preserving the richest existing structure instead of flattening a `BrandGuide` or `StyleReference` down to a raw `cssVariables` string. For Boxel built-in features, use the built-in Boxel Brand Guide at `@cardstack/base/Theme/boxel-brand-guide`.
