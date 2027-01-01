# BXL Quick Cookbook (The 6 Formulas That Cover 90% of Cards)

Always prefer `` computeVia: bxl`…` `` over a JavaScript `computeVia` function so the Node indexer evaluates the field without Chromium.

```ts
import { bxl, jq } from '@cardstack/bxl';
```

## 1. `cardTitle` (respecting `cardInfo.name` first)

```ts
@field cardTitle = contains(StringField, {
  computeVia: bxl`IF(LEN(TRIM(CardInfo.Name)) > 0, CardInfo.Name, IF(LEN(TRIM(Headline)) > 0, TRIM(Headline), "Untitled " & cardDisplayName()))`,
});
```

- `ISBLANK` is `false` for `""` and whitespace — use `LEN(TRIM(…)) > 0` for non-empty string checks.
- Always write parentheses on `cardDisplayName()`.

## 2. Full Name or Composite Label (Blank-Safe)

```ts
@field fullName = contains(StringField, {
  computeVia: bxl`TEXTJOIN(" ", TRUE, TRIM(FirstName), TRIM(LastName))`,
});
```

- Avoid `FirstName & " " & LastName` when either side can be blank (`&` propagates blank); `TEXTJOIN` skips empty parts cleanly.

## 3. Sum, Count, or Filtered Count Over `containsMany` / `linksToMany`

```ts
@field lineCount = contains(NumberField, {
  computeVia: bxl(jq`(.items // []) | length`),
});

@field subtotal = contains(NumberField, {
  computeVia: bxl`ROUND(SUM([Items[].Amount]), 2)`,
});

@field activeCount = contains(NumberField, {
  computeVia: bxl(jq`[(.tasks // [])[] | select(.status == "open")] | length`),
});
```

- Always wrap an iterating path in `[…]` inside `SUM([…])` / `AVERAGE([…])` so the aggregate gets one collected array, never a stream.

## 4. Derived Status / Tier (`IFS`)

```ts
@field costTier = contains(StringField, {
  computeVia: bxl`IFS(UnitPrice <= 0, "Free", UnitPrice < 25, "Standard", TRUE, "Premium")`,
});
```

## 5. Safe Percentage / Division (Zero-Guarded)

```ts
@field completionPct = contains(PercentageField, {
  computeVia: bxl`IF(TotalTasks > 0, ROUND((CompletedTasks / TotalTasks) * 100, 1), 0)`,
});
```

## 6. Markdown Word Count & Number Formatting

```ts
@field wordCount = contains(NumberField, {
  computeVia: bxl`words(markdownText(Body))`,
});

@field summaryLine = contains(StringField, {
  computeVia: bxl`formatNumber(WordCount) & " words"`,
});
```

## Common BXL Syntax Traps (Do Not Write)

- **Logical operators:** In formula `` bxl`…` ``, use `AND(a, b)`, `OR(a, b)`, `NOT(a)` — **never** JS `&&`, `||`, or spaced `| |` (the BXL parser rejects `&` and `| |`). Inside `bxl(jq\`…\`)`, use `and`, `or`, `not`.
- **Argument separators:** Use commas inside formula calls (`IF(cond, a, b)`), and keep `IFS(...)` concise (≤ 6 condition/value pairs; for larger maps, use `bxl(jq\`…\`)`).

## When NOT to Use `computeVia`

- **Current time (`TODAY()`, `NOW()`) or current user (`@User`)**: banned in the `derive` profile because indexed values would go stale. Compute "3 days ago" or "is overdue" in a component getter instead.
- **Formatting in the viewer's locale**: keep the raw number/date on the field and format in the template with `formatDateTime` / `formatCurrency` / `formatNumber`.
- **No JS `${…}` interpolation** inside `` bxl`…` `` — reference fields directly (PascalCase in `bxl`/`fx`, dot-paths `.field` in `jq`).

For full rules, error handling, cycles, and `bxl.with` shared helpers, read [`../SKILL.md`](../SKILL.md).
