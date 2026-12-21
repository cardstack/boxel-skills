---
validated: source-proven
---

# cardinfo-override-title — Override cardTitle to respect user input then fall back to a primary field

**What this gives you:** A CardDef where `@model.cardTitle` (the property every UI reads — card grids, browse views, the inspector) is computed from a primary field by default, **but still respects** any name the user explicitly typed into `cardInfo.name`. The fallback order matches what the catalog uses in production.

**When to use:** Every CardDef that has a natural primary identifier field — `headline`, `firstName + lastName`, `productName`, `slug`, `email`, etc. Without this override, your card shows up as "Untitled Project" everywhere until the user happens to set `cardInfo.name`, which they usually don't.

**The insight:** The base CardDef computes `cardTitle` from `cardInfo.name`, falling back to `Untitled <DisplayName>`. That's fine for cards where the user *will* explicitly name each instance — but for cards driven by data (a blog post identified by its headline, a person identified by name fields), you want the data to be the title. **Don't lose the user's ability to override though** — they may have typed a custom name in `cardInfo.name` deliberately, and your override should honor that.

The canonical order is:
1. Respect `cardInfo.name` if non-empty.
2. Else use the primary field.
3. Else a fallback: usually `Untitled <DisplayName>`, or any string that suits the card.

**Recipe shape:** a BXL formula, with `import { expression } from '@cardstack/bxl';`. `<PrimaryField>` is the field's name in PascalCase (`headline` → `Headline`).

```gts
@field cardTitle = contains(StringField, {
  computeVia: expression(
    'IF(LEN(TRIM(CardInfo.Name)) > 0, CardInfo.Name, IF(LEN(TRIM(<PrimaryField>)) > 0, <PrimaryField>, "Untitled " & cardDisplayName()))',
  ),
});
```

For multi-field composition, `TEXTJOIN` with `TRUE` skips blank parts:

```gts
@field cardTitle = contains(StringField, {
  computeVia: expression(
    'IF(LEN(TRIM(CardInfo.Name)) > 0, CardInfo.Name, IF(LEN(TEXTJOIN(" ", TRUE, TRIM(FirstName), TRIM(LastName))) > 0, TEXTJOIN(" ", TRUE, TRIM(FirstName), TRIM(LastName)), "Untitled " & cardDisplayName()))',
  ),
});
```

`cardDisplayName()` is the type's display name, the BXL form of `this.constructor.displayName`. [`bxl-authoring`](../../../bxl-authoring/SKILL.md) §12 covers it and the other card inputs a formula reads.

**Sister overrides for `cardDescription`:**

```gts
@field cardDescription = contains(StringField, {
  computeVia: function (this: Recipe) {
    if (this.cardInfo?.summary?.trim()?.length) return this.cardInfo.summary;
    return `${this.totalTime} · ${this.servings} servings`;
  },
});
```

**Gotchas:**
- **Reading `cardInfo.name` first is recommended, not required.** Skip it only when the title must always come from the field, and know the cost: an override that skips it leaves the card-info panel's Name input doing nothing, since the panel's heading shows `cardTitle` and nothing else on an ordinary card reads `cardInfo.name`.
- **Test for blank with `LEN(TRIM(…)) > 0`, not `ISBLANK`.** `ISBLANK` is false for `""` and for whitespace, so a cleared name would win over the primary field.
- **Prefer `"Untitled " & cardDisplayName()` to a hard-coded "Untitled …" string** — the `displayName` is set on the class and benefits from subclass overrides.
- **Don't reference computed fields in the computation.** Reading `CardTitle` (your own override) from within the formula creates a circular dependency. Use the raw fields (`Headline`, etc.) directly.
- **You can override `cardDescription`, `cardThumbnailURL`, and `cardTheme` the same way.** The base class only provides default pass-throughs.
- **For singleton-ish cards** where the title is conceptually fixed (`Blackjack`, `WeeklyDigest`), a static return is fine: `computeVia: function () { return 'Blackjack'; }`. But this is the exception.

**Source:** `boxel-catalog/blog-app/blog-post.gts` (primary-field-first form), `boxel-catalog/4b6602-wine-cellar-card-definition/wine-bottle.gts` (cardInfo-first form), `boxel-catalog/673fb6-blackjack-cardgame-definition/blackjack.gts` (static form). The base definition is `packages/base/card-api.gts:2905`.

**See also:** `theme-first-workflow` (the companion theme pattern for new cards), `boxel/references/core-concept.md` (the full CardInfo + computed pass-through reference), `boxel/references/core-patterns.md`.
