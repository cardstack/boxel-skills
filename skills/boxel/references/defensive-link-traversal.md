# Defensive Link Traversal

Reading a `linksTo` or `linksToMany` field is **not** the same as reading a `contains` field. A linked card is loaded lazily and can be broken. Until it resolves — and forever, if the link is broken — the slot reads as `undefined`. JavaScript that reads a linked field (a getter, a method, a helper) must guard every traversal, or the card throws. A `computeVia` formula in BXL reads a missing link as `null` instead of throwing, and needs only a fallback.

## The per-slot contract

| Field | What a read gives you | When it is `undefined` |
| --- | --- | --- |
| `linksTo` (singular) | `Card \| undefined` | not yet loaded, not-found (404), or errored |
| `linksToMany` (per element `arr[i]`) | `Card \| undefined` | that element is not yet loaded, not-found, or errored |

Key facts:

- **The slot accessor never exposes a sentinel.** A broken or pending link reads as plain `undefined` — there is no special placeholder object to detect in JavaScript.
- **`linksToMany` keeps the slot.** `arr.length` and iteration count are unchanged; broken/pending elements are `undefined` *holes*, not removed entries. So `arr[2]` may be `undefined` while `arr[3]` is a real card.
- **`undefined` is ambiguous on its own.** It means "no renderable card right now" — could be still-loading, could be terminally broken. When you must tell those apart, use `getRelationshipMembershipState` (below).

## Why you must guard *every* traversal

The trap is not just genuinely broken links. **Every prerender hits the lazy-load window**: the first time a card renders, its links are not yet loaded, so they read as `undefined` even when the data is perfectly fine. Unguarded traversal throws *during normal rendering*, not only in the rare broken case.

```ts
get friendsOfFriend() {
  return this.args.model.friends[0].friends; // friends[0] is undefined while loading → THROWS
}
```

```ts
return this.args.model.friends?.[0]?.friends ?? []; // guarded — yields [] until loaded, then the real list
```

A getter that throws during render turns the whole card into an error card. The guarded form degrades gracefully: it renders empty during the load window, then re-renders with real data once the link resolves (the field is tracked, so the recompute is automatic).

## In a computed field

Write the field as a BXL formula ([`card-definition-syntax`](../../card-definition-syntax/SKILL.md)). Every hop of a path that is missing reads as `null`, so there is nothing to guard. Add a fallback with `//` where a blank would mislead:

```ts
import { bxl, jq } from '@cardstack/bxl';

@field managerName = contains(StringField, {
  computeVia: bxl`Manager.Name // "Unassigned"`,
});

// Two links deep: either one may be missing
@field departmentName = contains(StringField, {
  computeVia: bxl`Manager.Department.Name // "Unknown"`,
});

// A list link derived from another link
@field teammates = linksToMany(() => Person, {
  computeVia: bxl`Manager.Reports // []`,
});
```

A `linksToMany` keeps its missing elements as holes, and a formula reads each hole as `null`. Drop them with `values` before you list or count. `SUM` skips them by itself:

```ts
@field memberNames = containsMany(StringField, {
  computeVia: bxl`[Members[].Name | values]`,
});

@field totalSalary = contains(NumberField, {
  computeVia: bxl`SUM([Members[].Salary])`,
});

// `.members | length` would count the holes too
@field loadedCount = contains(NumberField, {
  computeVia: bxl(jq`[.members[] | values] | length`),
});
```

## In a getter or method

JavaScript throws on the first missing link, so chain `?.` through every hop. Each link in the chain can independently be `undefined`:

```ts
// ❌ throws while `manager` is loading; even if present, `department` can be undefined
return this.args.model.manager.department.name;

// ✅ every hop guarded
return this.args.model.manager?.department?.name ?? 'Unknown';
```

Every element of a `linksToMany` can be `undefined`, so never assume `arr[i]` is a renderable card:

```ts
let members = this.args.model.members ?? [];

members.map((m) => m.name);                  // ❌ throws on the first missing slot
members.map((m) => m?.name).filter(Boolean); // ✅

members[0].role;           // ❌ assumes a card is there
members[0]?.role ?? 'TBD'; // ✅

members.length;                 // ❌ counts the holes too
members.filter(Boolean).length; // ✅ counts only present cards
```

## In templates and helpers

The same rule applies wherever a card author touches a link — templates, getters, and helper inputs:

```hbs
{{! ❌ throws while loading / on a broken link }}
<h2>{{@model.manager.name}}</h2>

{{! ✅ guard with #if, or optional chaining in a getter }}
{{#if @model.manager}}
  <h2>{{@model.manager.name}}</h2>
{{/if}}

{{! ✅ filter to renderable cards before #each }}
{{#each this.loadedMembers as |member|}}
  <li>{{member.name}}</li>
{{/each}}
```

```ts
// getter feeding the template above
get loadedMembers() {
  return (this.args.model?.members ?? []).filter(Boolean);
}
```

Never feed a possibly-`undefined` slot straight into a helper that dereferences it (`{{capitalize @model.manager.name}}`) — guard in a getter first.

## Reading structured failure state — `getRelationshipMembershipState`

Plain reads collapse every non-present state to `undefined`. When you genuinely need to distinguish *still loading* from *not-found* from *errored* — e.g. to show a tailored message — use `getRelationshipMembershipState` from `@cardstack/base/card-api`. It is a pure read (it never re-triggers the loader) and reports each slot's true state:

```ts
import { getRelationshipMembershipState } from '@cardstack/base/card-api';

// singular linksTo → one RelationshipState
let state = getRelationshipMembershipState(this, 'manager');

// linksToMany → one RelationshipState per element (broken slots included)
let states = getRelationshipMembershipState(this, 'members');
```

Each `RelationshipState` carries:

| Field | Meaning |
| --- | --- |
| `kind` | `'present'` \| `'not-loaded'` \| `'error'` \| `'not-found'` \| `'not-set'` — the single discriminator; branch on it |
| `value` | the `Card` when `'present'`, else `undefined` |
| `reference` | the target URL/id (absent for `'not-set'`) |
| `errorDoc` | the upstream error, present on `'error'` / `'not-found'` |

Use it to branch on intent rather than guessing from `undefined`:

```ts
let s = getRelationshipMembershipState(this, 'manager');
if (s.kind === 'not-loaded') return 'Loading…';
if (s.kind === 'error' || s.kind === 'not-found') return 'Manager link is broken';
return s.value?.name ?? 'Unassigned';
```

For **fixing** a broken link (recognising the DOM placeholder, following the URL to the linked instance, remediating), see [`diagnosing-broken-links.md`](../../boxel-environment/references/diagnosing-broken-links.md) — that is the consumer/operator side; this is the card-author side.

## Key principles

- A `linksTo` / `linksToMany` slot is `Card | undefined` — treat `undefined` as the default, present as the exception.
- Guard during the lazy-load window, not just for "broken data": **every prerender** reads links as `undefined` first.
- In a `computeVia` formula, a missing link is `null`: add a `//` fallback, and drop holes from a list with `values`.
- In JavaScript, optional-chain every hop (`a?.b?.c`), provide a fallback (`?? default`), `?.` inside `.map`, `== null` skip in loops, `.filter(Boolean)` before counting or rendering.
- Never assume `arr[i]` is renderable, and never assume `arr.length` equals the number of present cards.
- Reach for `getRelationshipMembershipState` only when you must distinguish loading vs not-found vs error; for the common case, optional chaining is enough.
