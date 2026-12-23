# Date math in Boxel cards

A surprisingly common source of wasted time. The runtime types of `DateField` / `DateTimeField` aren't well-documented, and several intuitive moves don't work.

## What the runtime gives you

```gts
@field publishedAt = contains(DateTimeField);
@field birthday = contains(DateField);
```

At runtime, in a Component getter or a BXL formula, the value is:

- **`Date` object** for `DateField` / `DateTimeField` once the card has been loaded and deserialized.
- **`null`** if the field has never been set.
- **`string`** (ISO) when the host is serializing for save (briefly — you usually don't see this).

A `DateField` value is **local midnight** of its day: it parses `YYYY-MM-DD` in the viewer's time zone and displays in local time. Build one with `new Date(y, m - 1, d)`. `new Date('2026-10-16')` and `'…T00:00:00Z'` are UTC midnight, which displays (and saves) as the previous day west of UTC.

For computation, treat it as `Date | null` and code defensively.

A computed field is a BXL formula, not a JavaScript function ([`card-definition-syntax`](../../card-definition-syntax/SKILL.md)), and a date behaves differently there: `<` and `>` on two dates are always false, `=` is always true, and `EndDate - StartDate` fails the card. The formulas below convert the dates first.

## Idioms that work

### Day difference (whole days between two dates)

```gts
import { bxl, jq } from '@cardstack/bxl';

@field daysBetween = contains(NumberField, {
  computeVia: bxl(jq`
    def seconds(d): d | tojson | fromjson | .[0:19] + "Z" | fromdateiso8601;
    if .startDate and .endDate
    then (seconds(.endDate) - seconds(.startDate)) / 86400 | round
    else null end
  `),
});
```

The `round` absorbs the hour a clock change adds or removes. `DATEVALUE(EndDate) - DATEVALUE(StartDate)` doesn't: it can be a day out when the clocks change between the two dates.

### Which of two dates is later

```gts
@field late = contains(BooleanField, {
  computeVia: bxl`.dueDate != null and .arrivedDate != null and (.arrivedDate | tojson) > (.dueDate | tojson)`,
});
```

### "Today" in the card's wall clock

```ts
get today(): Date {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  return d;
}
```

This is a Component getter. It re-evaluates each render, so "today" stays current. A computed field can't read the clock at all: `TODAY()` and `NOW()` are refused, because the value is stored when the card is indexed.

### "Is overdue?" (more than N days ago)

```ts
// In a Component getter, not a field: it needs the current time.
get isOverdue(): boolean {
  const { dueAt, status } = this.args.model;
  if (!dueAt || status === 'done') return false;
  return dueAt.getTime() < Date.now() - 7 * 86_400_000; // 7 days
}
```

To search for overdue cards, filter on the stored `dueAt` with a `range` and put today's date in the query.

### Streak / consecutive days

For "consecutive days back from today through a `linksToMany(CheckIn)`":

```ts
// In a Component getter (NOT computeVia — needs `new Date()` at render).
// module scope
const pad = (n: number) => String(n).padStart(2, '0');
const dayKey = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; // YYYY-MM-DD, local

// in the component
get currentStreak(): number {
  const checkIns = this.args.model.checkIns ?? [];
  const days = new Set(
    checkIns
      .map(c => c?.date)
      .filter(Boolean)
      .map((d: Date) => dayKey(d)) // local-day bucket
  );
  let streak = 0;
  const cursor = new Date();
  cursor.setHours(0, 0, 0, 0);
  while (days.has(dayKey(cursor))) {
    streak += 1;
    cursor.setDate(cursor.getDate() - 1);
  }
  return streak;
}
```

Key days with local parts, as `dayKey` does, not `toISOString().slice(0, 10)`. `toISOString` is UTC, so a local-midnight date lands on the previous day east of UTC, and the key stops matching a stored `YYYY-MM-DD` value.

### Max of an array of datetimes

```ts
@field lastTouched = contains(DateTimeField, {
  computeVia: bxl(jq`[.notes[].createdAt | values] | max_by(tojson)`),
});
```

`values` drops notes with no date, and an empty list gives `null`. Plain `max` picks the wrong date, because it compares the dates themselves.

## Idioms that DON'T work

### ❌ Template helpers inside `computeVia`

```ts
// ❌ Don't do this — formatDateTime is a Glimmer helper, not a BXL function
@field dateLabel = contains(StringField, {
  computeVia: bxl`formatDateTime(Date)`,
});
```

Format dates inside templates instead:

```hbs
{{formatDateTime @model.date size="medium"}}
```

If you need a formatted string in a getter, or any function a template or loop calls, use an `Intl.DateTimeFormat` built once at module scope. Never construct one inside the function: each date formatter holds memory outside the JavaScript heap that the garbage collector does not count, so a per-row formatter grows the tab by GBs until the render is killed. That part is a memory hazard, not a speed tip. Calling `toLocaleDateString` / `toLocaleString` with options there rebuilds a formatter internally on every call, which costs CPU per row instead. See Cardinal Rule 18, and [`boxel-workspace-cardinal-rules/SKILL.md`](../../boxel-workspace-cardinal-rules/SKILL.md) #13 for the module-level cache to use when the time zone varies:

```ts
const shortDate = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' }); // module scope

return this.date ? shortDate.format(this.date) : undefined;
```

### ❌ Inline arithmetic in templates

```hbs
{{!-- ❌ Glimmer doesn't allow operator expressions --}}
<div style="width: {{this.totalDays * 30}}px" />
```

Move math into a getter and return an `htmlSafe` string. A plain string bound to `style` is stripped by Glimmer at runtime (style bindings require a `SafeString`), and a concatenated `style='width: {{…}}px'` attribute fails lint (`no-inline-styles` + `style-concatenation`):

```ts
import { htmlSafe } from '@ember/template';

get widthStyle() { return htmlSafe(`width: ${this.totalDays * 30}px`); }
```

```hbs
<div style={{this.widthStyle}} />
```

For setting a single CSS custom property, the `cssVar` helper is lighter than a getter. See [`styling-design.md`](styling-design.md) "Dynamic inline styles".

### ❌ TypeScript thinking the value is a string

Sometimes TS infers `string` for `DateTimeField` access (depending on import chain). If the value is actually a `Date` at runtime but TS complains, cast narrowly:

```ts
const finished = this.finishedAt as unknown as Date | null;
if (finished) { /* ... */ }
```

Don't `as any` — it hides real bugs.

## Auto-refresh at midnight

There's no built-in "refresh this card when the date rolls over". `currentStreak` and similar live computations only refresh when the user interacts with the card. If you need true wall-clock liveness, that's a host-level concern (the realm doesn't re-index on schedule); accept that the streak count is "as of last render" and call it good.

## Format reference (template-side)

```hbs
{{formatDateTime @model.date size="tiny"}}    {{!-- today-aware compact date/time --}}
{{formatDateTime @model.date size="short"}}   {{!-- compact date --}}
{{formatDateTime @model.date size="medium"}}  {{!-- standard date/time --}}
{{formatDateTime @model.date size="long"}}    {{!-- detailed date/time --}}
```

Imported from `@cardstack/boxel-ui/helpers`. See `formatters.md` for the full formatter list.

## Quick check

If your computation involves `new Date()` or "right now": Component getter, not `computeVia`.
If your computation involves template formatting helpers: template, not `computeVia`.
If your computation only reads other fields: a BXL formula in `computeVia`.
