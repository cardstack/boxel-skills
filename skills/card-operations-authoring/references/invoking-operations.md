# Invoking Card Operations (`operations()`, `atomic()`, `canInvoke`)

## 3. Invoking

```ts
import { operations } from '@cardstack/base/operations';

let result = await operations(report).addComment({ body: 'Reviewed.' });
let created = await operations(Report).create({ headline: 'From class' });
```

Nothing hangs off the instance itself — a card's property namespace belongs to
its author's fields — so a card is passed to a function the way it is to
`isSaved(instance)`.

**Typing an instance call.** TypeScript cannot read a class's statics through an
instance type, so name the class to get typed members:

```ts
get ops() {
  return operations<typeof PatientRecord>(this.record);
}
```

A call that names no class still works and still reaches every operation; its
members simply take any payload.

### What a write answers

```ts
{
  id: string,
  version: string,
  generation: number | null,
  indexPending?: true,
  lastModified: number,
}
```

plus `lid` on a create **that a batch staged** — a single
`operations(Class).create(…)` names no local id, so none comes back. A write
reports identity and version rather than reprinting the document: the caller
supplied the state, and reconciling against the version is the common case. A
`read` answers its document. A `delete` answers `null`.

`generation` is the index generation the write landed on. It is `null`, with
`indexPending: true`, when the realm answered before indexing the write — see
below. The write has landed either way; `indexPending` is about reading it back
through the index, not about whether it happened.

### Waiting for indexing — or not

By default a write waits for the realm to index it before answering, so that a
search straight afterwards finds it. Indexing renders each card it visits, so
the wait is bounded: past a few seconds the realm answers anyway, with
`indexPending: true`, and indexing finishes afterwards.

A card that does not need to read its own write back through the index can skip
the wait. The option goes where the bucket is built, and covers every write
that bucket makes — a single call and an `atomic()` batch alike:

```ts
await operations(this.classroom, { skipIndexWait: true }).update({
  attributes: { teacherIds },
});

await operations(report, { skipIndexWait: true }).delete();

await operations<typeof PatientRecord>(this.record, {
  skipIndexWait: true,
}).atomic((b) => {
  /* … */
});
```

The answer comes as soon as the write is stored, with `indexPending: true`.

**What skipping costs.** Reads that go through the search index can miss the
write until its index event arrives — normally moments later, longer when the
realm is busy indexing. That includes `operations(card).read()`. Opening the
card, or loading it through the store, waits a little for the writer's own
pending indexing (up to about ten seconds) and then reads whatever the index
holds, so treat even those as eventually consistent when indexing is slow.
Other users and other sessions see the write when its index event reaches them,
as they would anyway.

**When to skip.** Skip when nothing after the write reads back or searches for
what it just wrote:

- the write's answer (`id`, `version`) is all the caller reads;
- the card re-renders from the index event the write produces (the usual case
  for a button on the card's own template);
- a saved search or `searchResultsComponent` that refreshes itself as the realm
  indexes, rather than a one-off search issued straight after the write.

Keep the default when the next step is a search that has to include the write,
such as creating a card and then listing "all cards of this type" with a
one-shot `_search` in the same handler.

The store takes the same option for a card save and a card delete:
`store.add(card, { skipIndexWait: true })` and
`store.delete(id, { skipIndexWait: true })`. The `invoke-card-operation` tool
takes it as a `skipIndexWait` input and reports `indexPending` in its result.

### Batches

`atomic()` commits several operations all-or-nothing, in one realm:

```ts
await this.ops.atomic((b) => {
  let consult = b.requestConsult({ specialty, question });
  b.addConsult({ consult });
  b.on(this.record.auditLog).record({ what: 'consult requested' });
});
```

`b.create()` and every declared operation answer a **handle**. A create's handle
is the local id a later entry links the new card by — the one spelling of a link
to a card that has no URL yet.

- `b.on(card)` targets another card in the same realm. A card in another realm is
  refused: a batch commits under one realm's write lock.
- `b.find(filter, { field, expect })` targets whatever the realm matches.
- `b.parallel((p) => …)` and `p.serial((s) => …)` nest to any depth. The top
  level is serial, and results mirror the nesting.
- Returning handles from the builder types and orders the results; returning
  nothing answers every entry's result positionally.

**No read-your-own-writes.** A read entry sees pre-batch state. Two members of
one parallel group that write the same card are a `conflicting-targets` refusal,
because members are evaluated against the state the group started from — two
entries touching one target belong in serial order. A `b.find` filter runs
against the index as the batch found it, so a card an earlier entry creates is
not one it can match.

**Every entry is gated, and one refusal refuses the batch.** Each entry is
judged on its own target, an `expect: 'many'` target card by card, and a single
refusal answers the whole batch with that entry's error and zero writes. An
entry the realm's policy decides is judged inside the write lock, against what
the entries before it in a serial run left (in a parallel group, against what
the group started from), so a write that follows another to the same card is
judged by the card that write leaves. A create against a type is judged by the
card it would mint; a create anchored on a card is judged by that card.

Under a policy, for a caller the realm's permissions decline:

- **A `b.find` filter is an ad-hoc search**, authorized as `query` on its type
  with that type's `query` grants composed into it, so it finds only the cards
  those grants admit. With no such grant it finds nothing: `expect: 'one'`
  answers 400 "matched no card", the answer a filter matching nothing gets,
  and `expect: 'many'` runs against `[]`. The entry's own operation is then
  gated on each card found, so a batch that finds its targets needs both
  grants.
- **A found card the entry's operation refuses answers a 404
  `target-not-found` that names no card**: no `id`, the detail
  `no such target`, and the entry only by position — its own position (`0`
  for a top-level entry) for `expect: 'one'`, `[0].boxel:target[n]` for the
  nth card an `expect: 'many'` found.
- **For one who may not read the realm, it mints the ids of the cards the
  batch creates.** A `lid` still links cards within the batch and comes back
  beside the minted id as `{ lid, id }`, but it does not name the file (§6). A
  caller who may read the realm names their own, as any writer does.

### Saved searches

A declared `query` is **the one member that is not awaited**. It answers a live
entries resource that re-runs as realms index:

```ts
@cached
get onThisUnit() {
  return operations(PatientRecord).admittedOnUnit.query({
    careUnit: this.args.model.unitName ?? '',
  });
}
```

```hbs
<@context.searchResultsComponent @query={{this.onThisUnit}} @mode='hover' />
```

Calling it answers the resource; `.query()` answers the wire query, which is what
a card hands to `@context.searchResultsComponent` to render the rows itself.

Every call builds an **independent** search with its own realm subscriptions, so
make the call **once** and hold what it answers: a field, a one-time assignment,
never an uncached getter and never during render.

A field is the plain form, and it fixes the payload at construction. Where the
payload arrives later — `@model` is typed with every field optional, because a
template renders a card that may still be loading — a `@cached` getter is the
variant that lets it through, at the cost of building a fresh search whenever
what it reads changes. A payload whose values are tracked moves an existing
search without a second call, so reach for the getter only when the payload
itself is not.

**A search that compares against the caller answers nothing when the session
cannot supply one** — nobody signed in, or a render, which authenticates as
itself. That is the one silent case, and it applies only to a declaration that
reads `actor()` — which is the search worth guarding:

```hbs
{{#if this.myPatients}}
  <@context.searchResultsComponent @query={{this.myPatients}} @mode='hover' />
{{/if}}
```

The search component treats an absent query as idle, so a card may hand it over
either way; the guard is what lets the surrounding markup say something else
instead. A search that names no `actor()` always answers, so guarding one buys
nothing. Everything else — a payload the declaration cannot resolve, a realm
scope that will not resolve — is raised at the call rather than swallowed.

**A saved search is as fresh as the index.** It reads the search index, which
lags a write until that write is indexed. To read a card just written, read the
card.

### A saved search on the wire

`.query()` answers the search this side lowered, plus three members that name
it — `operation`, `on` (the declaring type's code ref) and `params`:

```ts
{
  operation: 'admittedOnUnit',
  on: { module: '…/patient-record', name: 'PatientRecord' },
  params: { careUnit: '4 West' },
  filter: { … },  // lowered here; the realm replaces it
  sort: [ … ],
  realms: ['https://example.com/hospital/'],
}
```

**The realm runs its own resolution, never the caller's.** It reads the
declaration from its own definition of `on` and lowers it again with `params`
and the user it authenticated, so `actor()` comes from the token, whatever the
payload says about anyone. The declared filter replaces the caller's — even
where the declaration writes none — and a declared `sort` or `page` stands over
the caller's. The caller still supplies the fieldset, `cardUrls`, `scope`, the
`htmlQuery` binding in its filter, and `sort` / `page` where the declaration
names none; which rows match is never theirs to choose. The host ignores the
filter, sort and page lowered here; what this side's lowering still decides is
which realms the request names, so a stale definition on the client can change
which realms are searched, never which rows they return.

**Only the realms the request names are searched.** A declaration that names
its own `realms` is narrowed to the ones the request names; one that names none
searches the request's. A realm's own `_search` searches that realm alone.

**`query` is not a saved search's name.** It is reserved: `@operation` refuses
it, and lowering records `reserved-name`. A grant on `query` is the grant for
ad-hoc searches — see
[`realm-policy-authoring`](../../realm-policy-authoring/SKILL.md) §7.

| Request                                                              | Answer                      |
| -------------------------------------------------------------------- | --------------------------- |
| An operation the type does not declare                               | 404 `unknown-operation`     |
| An `on` the realm cannot resolve                                     | 404 `target-not-found`      |
| An operation that is not a query, the bare base name `query` included | 400 `invalid-params`, or the refusal invoking it would get (405 `operation-not-allowed` for one the type doesn't carry, 404 `unknown-operation` for one it doesn't declare) |
| A declaration carrying lowering findings                             | 422 `invalid-operation`     |
| No `on`, `params` that is not an object, a declared param left out   | 400 `invalid-params`        |
| A declaration reading `actor()`, and nobody authenticated or a render the realm runs as itself | 401 `actor-required` |
| The declaration's realms and the request's share none                | 400 `invalid-params`; the detail does not list the declaration's realms |

**None of these applies when no realm the request names could contribute a
row.** On `_federated-search`, when every named realm is archived, or is one the
caller cannot read whose policy could not admit them, the declaration is never
read: the answer is 200 with no rows, even for an unknown operation or a
malformed request.

**A declaration that cannot be read is a realm that did not answer.** The realm
reads it through one the caller reads, or failing that one their policy
reaches, passing over any that will not mount. When none mounts, the answer is
200 with no rows and `meta.incomplete: true`.

### What a policy does to a search

**Each realm applies its own policy to its own rows.** A caller the realm's
permissions let read it is served every matching row, and no policy is loaded.
For a caller they decline, the realm composes the grants its policy holds for
the search into it and serves the rows those admit, or none. What a realm named
in `_federated-search` contributes:

| Realm                                                   | Contributes                                                  |
| ------------------------------------------------------- | ------------------------------------------------------------ |
| One the caller reads                                    | Every matching row; no policy is loaded                      |
| Unreadable, with a policy but no grant for this search  | No rows, 200 — byte-identical to a grant that matches nothing |
| Unreadable, with no policy                              | No rows; the realm is not mounted, and its `realm.json` is read from disk |
| Unreadable, and its policy cannot be judged — the realm won't mount, the policy won't load or compile, or a compiled grant filter throws when the search runs (a grant recording `policy-not-filterable` just contributes nothing) | Counted failed: its rows are withheld, the other realms answer, and the result carries `meta.incomplete: true` |
| Archived                                                | No rows                                                      |
| Not public, from an anonymous caller                    | The rows its anonymous `query` grants admit where its policy opens `query` to callers who aren't signed in, or counted failed (`meta.incomplete: true`) once the caller is over its anonymous rate limit; no rows where it doesn't. When none of the named realms the caller can't otherwise read admits them, 401 for the whole request |
| A URL the registry does not know                        | 404 `Realms not found`                                       |

**A realm's own `_search` differs from `_federated-search`.** A realm with no
policy answers a caller who cannot read it with the permissions' 403, where
`_federated-search` answers no rows. A realm whose policy won't load or compile
refuses such a caller with a 500 "Policy unavailable", where
`_federated-search` counts it failed. An archived realm that names a policy
answers a caller its policy reaches with the archived 403 whenever their grant
would return a row, where `_federated-search` answers no rows.

**What a search is authorized as.** A saved search is invoked under its own
name, on the type that declares it. An ad-hoc search is invoked as `query` on
the type its filter targets:

- A filter anchored on one type (`type`, or a predicate's `on`) consults that
  type's `query` grants.
- An `every` consults the type of each anchored branch.
- An `any` whose every branch is anchored is judged type by type, each type's
  grants admitting only that type's cards (`{ on: Type, any: [...] }`). One
  unanchored branch leaves the whole `any` unanchored.
- A filter with no anchor, or one naming a type the realm cannot resolve,
  consults no grant: the permissions alone decide, so a caller only a grant
  reaches gets no rows, not a refusal.

A grant-reached caller never finds file rows — `query` is carried by card types
only — and a `read` grant never lets anyone enumerate a type.

**Revocation reaches search at reindex.** A search judges a grant against the
index, so a card whose edit takes a caller out of a grant (their id removed from
the field it reads) still lists for them until the card is reindexed. A direct
`GET` judges the stored card and refuses at once.

**A filter and a grant on one path into a list must meet in one element.** The
caller's filter and the grants run as one query, so when both test the same
path into a list (the list itself, or the same field of the cards it links to),
one element of the list must satisfy both. Conditions on different fields of a
list's items are each met by any element, not necessarily the same one. A
teacher whose grant reads `.teacherIds | any(. == actor())` finds every
classroom they teach by searching `teacherIds` for themselves, and none of those
classrooms by searching `teacherIds` for a colleague, not even one that lists
them both. A classroom another of their `query` grants admits, such as one they
own, is still found. Write such a search against another field. A saved search's
own filter is composed the same way. The limit only ever removes rows; it never
admits one the grant does not.

**A render the realm runs as itself is never scoped to a viewer.** Its search
consults no policy, and a realm it cannot read contributes no rows, so the
prerendered HTML is the same for everyone. That is also why a saved search
reading `actor()` answers nothing there.

### `meta.policyScopedRealms`

A result some policy shaped carries `meta.policyScopedRealms`: a list of realm
URLs, not a flag. It lists every realm the caller does not read outright,
whatever that realm contributed, and on a saved search every realm the request
named. It reads the same whether a grant admitted rows or none, so it never
says whether the caller holds a grant.

It matters to a card that merges cards it holds into a result. Of the search
surfaces, only `getCards` with `isLive: true` does that itself, through its
client-side arm, and that arm never adds a card from a listed realm that the
server did not return, and never adds one from a realm no completed search has
answered unless the session reads that realm. Listed realms' returned rows
still narrow as cards change; they never widen. `getSearchEntriesResource`,
`@context.searchResultsComponent` and saved searches run no client-side arm. A
card doing its own merge follows the same rule: a card from a listed realm that
the result did not return may be one the realm withheld.

### Asking first: `@context.canInvoke`

A control for an operation the caller may not use should not render. Rendering
every control and letting the refusal arrive after the click is the failure
this API exists to prevent. `@context.canInvoke` asks the realm what its gate
would decide:

```gts
import { on } from '@ember/modifier';
import { tracked } from '@glimmer/tracking';
import { CardDef, Component, contains, field } from '@cardstack/base/card-api';
import StringField from '@cardstack/base/string';
import {
  operation,
  operations,
  OperationsError,
  params,
  type OperationDeclaration,
} from '@cardstack/base/operations';

class Isolated extends Component<typeof Classroom> {
  @tracked refusal: string | undefined;

  get record(): Classroom {
    return this.args.model as Classroom;
  }

  // Only `false` is the realm saying no. `undefined` is no answer yet, and
  // it is also all a render with no `canInvoke` ever gets.
  get hideRename(): boolean {
    return this.args.context?.canInvoke?.('rename', this.record) === false;
  }

  rename = async () => {
    this.refusal = undefined;
    try {
      await operations<typeof Classroom>(this.record).rename({
        title: 'Renamed',
      });
    } catch (err) {
      this.refusal =
        err instanceof OperationsError
          ? (err.detail ?? err.message)
          : String(err);
    }
  };

  <template>
    <h1>{{@model.title}}</h1>
    {{#unless this.hideRename}}
      <button type='button' {{on 'click' this.rename}}>Rename</button>
    {{/unless}}
    {{#if this.refusal}}
      <p role='alert'>{{this.refusal}}</p>
    {{/if}}
  </template>
}

export class Classroom extends CardDef {
  @field title = contains(StringField);

  @operation static rename = {
    base: 'transform',
    params: { title: StringField },
    set: { title: params('title') },
  } satisfies OperationDeclaration;

  static isolated = Isolated;
}
```

`canInvoke(operation, target, { realm }?)` answers `boolean | undefined`,
synchronously, and the template re-renders when the answer lands. A target is
a saved card, its URL, or a card class. A class asks whether a card of that
type may be created, or a `query` it declares run, in `realm` — by default the
session's default writable realm, where a create that names no realm lands.

- **Guard for its absence.** Operator mode and host mode provide it. A
  prerender and freestyle do not, so read it as
  `this.args.context?.canInvoke?.(…)`. Inside the prerender app it answers
  `undefined` even where something provides it: that render authenticates as
  itself, and its answer would bake one identity's permissions into HTML
  everyone is served. The live render that follows asks for itself.
- **Hide on `false`, never on `undefined`.** `undefined` covers a pair still
  being asked, a request that failed, an unsaved card, a card in a realm the
  session does not know, and a class with no realm to ask. A failed request is
  left unanswered rather than denied, and nothing retries it until a later read
  asks again — so a control disabled on `undefined` can stay disabled. Leave it
  visible and let the call's own refusal speak.
- **It is advisory.** The invocation is gated again, against the state as it is
  then, so `true` is what the answer was a moment ago. Handle the refusal
  anyway, as the `catch` above does, and never skip anything on a `true`.
- **Reads are coalesced.** A read enrols its pair rather than fetching. Every
  pair first read in one render pass goes out on the microtask after it, as one
  `POST {realm}/_capabilities` per realm, split into requests of at most 100
  pairs. Thirty cards gating three controls each cost one request.
- **Answers follow their inputs.** A held answer is asked again when a realm
  index event names its card; every type pair in the realm is asked again on
  any of its index events; every pair in the realm is asked again on a full
  reindex or a change to the realm's config. What no event carries — a policy
  card in another realm, a permission change — is caught by staleness: the
  first read of an answer at least 5 seconds old asks again. That re-ask
  happens on a read, so it lands when the template next renders. The held
  answer is served while the realm is re-asked, so the control does not
  flicker. A session ending drops every answer.

### What the answers mean

**Every pair is asked of the realm**, callers its permissions allow included;
the realm answers those from its permissions without loading a policy. Never
answer locally from `canWrite` instead: it says yes to an operation the type
does not carry and to a card that is gone, where the gate says no, and it is
no answer at all for an operation built on a read.

**An answer covers every route that writes the card.** The host's editor and
its Delete send the card+json `PATCH` and `DELETE`, which run the declaration
`operations()` runs (§2), so a control gates on `canInvoke` whichever of them
it writes through.

**`canInvoke` surfaces no `conditional`.** It answers `allowed`, so a
conditional answer reads as `true`. On the raw `_capabilities` answer,
`conditional: true` appears only for a create against a type whose matched
grant has a `where`, and only for a caller who may read the realm: the
predicate still runs on the card the create mints. A write on a stored card is
decided definitely, by running the predicate against the card as stored.

**In a realm that names a policy, a signed-in caller who may not read it gets
a bare boolean** — no `reason`, no `conditional` — so a card no grant admits
answers exactly as a card that is not there. Their create against a type whose
grant has a predicate answers a bare `true`. In a realm with no policy, such a
caller's whole request is refused with the permissions' 403, and `canInvoke`
stays `undefined` for every pair.

**An operation built on `query` is asked with the type that declares it** as
the target; a card target answers `false`, as invoking the query on a card is
refused. A caller who may read the realm is told `true`. A signed-in caller who
may not is judged as the search that runs the query judges them: `true` where
the realm's policy holds a grant on it for that type that compiles to a search
filter (see [`realm-policy-authoring`](../../realm-policy-authoring/SKILL.md) §7),
otherwise `false`. That `true` says the search will run, not that it will match
anything: a caller the filter matches no rows for is told `true` and sees an
empty list. A request that authenticated nobody, from a caller who may not
read the realm, is refused whole with 401 (`actor-required` under a policy),
so `canInvoke` answers `undefined`.

### `POST {realm}/_capabilities`

What `canInvoke` sends, for a command or a script that asks directly. The
request authenticates as any realm request does.

```json
{
  "checks": [
    { "target": "https://example.com/school/Classroom/7b2", "operation": "rename" },
    { "target": { "module": "https://example.com/school/classroom", "name": "Classroom" }, "operation": "create" }
  ]
}
```

A target is a card URL or a type `{ module, name }`. A request carrying more
than 100 pairs, a body that is not JSON, or a pair missing its `operation` or
`target` is refused whole with 400 `invalid-params` — a truncated answer would
read as a list of denials.

```json
{
  "checks": [
    { "operation": "rename", "target": "https://example.com/school/Classroom/7b2", "allowed": false, "reason": "policy-predicate-failed" },
    { "operation": "create", "target": { "module": "https://example.com/school/classroom", "name": "Classroom" }, "allowed": true, "conditional": true }
  ]
}
```

Answers are positional, each echoing its question, served as JSON with
`cache-control: no-store`. A pair sent twice is decided once. `reason` is the
code the invocation itself would carry — for example
`operation-not-permitted`, `policy-predicate-failed`, `operation-not-allowed`,
`invalid-operation`, `unknown-operation`, `target-not-found`,
`wrong-entry-point`, or, for a reader, `internal-error` for a pair the realm
could not decide.
A write no policy may judge is refused without asking one: `actor-required`
when nobody is signed in, `operation-not-permitted` for a signed-in caller
whose session may only read or whose realm names no policy. A caller who may
not read the realm never gets a `reason`.

A check runs the gate and nothing past it: it stages nothing, takes no lock,
enqueues no index job and broadcasts no event.

A create asked about a type is judged where its card would land with no
directory or creation path named: in the create's declared directory, or at
the root (§2). Under a policy whose create grants are limited to paths, that
answer can be `false` though the caller may create elsewhere.

**Which paths a caller is granted.** Add `grantedPaths`, a list of
`{ type, operation }`, to ask under which paths the caller may invoke an
operation on cards of a type, such as where to offer a create:

```json
{
  "grantedPaths": [
    { "type": { "module": "https://example.com/blog/blog-post", "name": "BlogPost" }, "operation": "create" }
  ]
}
```

```json
{
  "checks": [],
  "grantedPaths": [
    { "type": { "module": "https://example.com/blog/blog-post", "name": "BlogPost" }, "operation": "create", "paths": ["blog/drafts/", "guest-posts/"] }
  ]
}
```

- **`paths`** is `"none"`, `"every"` (the realm's permissions already allow the
  operation, or a grant with no path limit does), or the realm-relative
  prefixes the grants cover: a directory ends in `/`, and a file doesn't. Each
  is covered by both a rule's and its grant's paths. A request that asks only
  `grantedPaths` may leave `checks` out.
- **A create's paths are where its card lands**, not the directory the create
  is aimed at. A create aimed at `D` lands at `D/<type directory>/<id>.json`,
  so a grant on `BlogPost/` comes back as `BlogPost/`, which admits a create
  aimed at the root, and a grant on one file comes back as that file. To offer
  directories to aim a create at, derive them from these with the type's
  directory.
- **A grant whose `where` reads the card is left out**, since no path can
  answer it, so a target asked about in `checks` stays the final answer. A
  grant whose `where` reads nothing of the card counts where it holds for the
  caller. The config card, policy cards and ignored paths are never granted,
  whatever a prefix covers. For a file's `update`, only grants with no `where`
  count, as the gate admits a file write through no other.
- **These answer `"none"`**, as their `checks` pair would refuse them:
  - an operation the type declares but that failed to lower, since invoking
    it fails whatever the policy says;
  - for a caller who isn't signed in, an operation that reads `actor()`;
  - a create from a caller whose writes the realm declines outright, such as
    one who isn't signed in: the realm places their card at the root, beneath
    its type's directory, so no path is theirs to choose, and their `checks`
    pair says whether they may create there.
- **A caller who isn't signed in is counted only through grants that open to
  them** and whose blocklist lets their address in. A grant whose rate limit
  they have used up still counts, as the gate keeps it eligible.
- **Only a caller whose permissions let them read the realm gets the list.**
  They can already see every directory. Anyone else gets a response with no
  `grantedPaths` at all, since a directory's name can be sensitive: such a
  caller creates through an app or form that knows where it creates.
- `grantedPaths` entries count with `checks` against the cap of 100.
