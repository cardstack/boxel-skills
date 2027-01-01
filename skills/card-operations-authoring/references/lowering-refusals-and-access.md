# Lowering Refusals, Caller Errors, Access Posture & Worked Reference

## 4. What lowering refuses

These are recorded when the module is indexed, not thrown. An operation carrying
findings has no runnable form, and invoking it is refused with
`invalid-operation`.

| Finding                   | What it means                                                      |
| ------------------------- | ------------------------------------------------------------------- |
| `unknown-field`           | A clause names a field the type does not have                       |
| `not-a-collection`        | Appending to, or asserting over, a single-value field               |
| `undeclared-param`        | `params('x')` for a key `params` does not declare                   |
| `computed-write`          | A write into a computed field — the next read overwrites it         |
| `read-only-write`         | A write into a query-resolved field, or the card's `id`             |
| `link-collection-replace` | A `set` replacing a whole link collection — use `append`            |
| `path-crosses-collection` | A dotted path crossing a collection addresses nothing               |
| `link-requires-identity`  | A link position holding something that is not a card identity       |
| `write-through-link`      | A write whose path crosses a `linksTo` / `linksToMany`              |
| `unsearchable-read`       | Reading across a link not marked `searchable`                       |
| `unsnapshotted-assert`    | An `assert` over a computed or linked path without `snapshot: true` |
| `unresolved-type`         | A class no module exports under a name                              |
| `actor-not-a-card`        | An `actor()` where a card identity belongs                          |
| `invalid-program`         | A raw program that does not parse                                   |
| `invalid-query`           | A declared query the query grammar refuses                          |
| `reserved-name`           | An operation named `readSource` or `query`, or built on `readSource` |
| `base-not-carried`        | A base the def type does not carry                                  |
| `unrunnable-program`      | A program on a base that runs none                                  |
| `incomplete-append`       | An `appendContainsMany` that does not say what to append where      |
| `instance-out-of-scope`   | An `instance()` in a declared append, which never loads the document |
| `links-without-assembly`  | `links` on a base other than `read` or `query`, which assembles no link closure |
| `invalid-link-strategy`   | A `links` value its base can't apply — including `none` on a `read` (§2) |
| `html-without-rendering`  | `html` on a base other than `read` or `query`, which serves no prerendered HTML |
| `invalid-html-declaration`| `html` that isn't an object naming prerendered formats, each `shareable` or `unshareable` |
| `output-on-card-route-write` | `output` on a card's `create`, `update` or `delete`, which every write route answers in its own way (§2) |
| `invalid-create-placement` | A `directory` or `allowCreationPath` on a base other than `create`, a `directory` that isn't `{ setting, default }` with a directory as its default, or an `allowCreationPath` that isn't a boolean (§2) |
| `invalid-label`           | A `label` that isn't a single short line of plain text (§2)         |
| `invalid-request`         | A `callApi` request that can't be sent as written: a relative URL, a `*` in the host, a `path` value no `{name}` takes, an object where text is sent, a `form` that isn't an object of named fields, two bodies, a body on `GET` |
| `invalid-slot`            | Something that looks like a slot and isn't — `{{apiKey\|rot13}}`     |
| `slot-placed-twice`       | One slot in two places in a request                                  |
| `slot-name-reused`        | One name for a `userKey` slot and an `apiKey` slot                   |
| `slot-out-of-place`       | A slot in the URL as written, a header, query or form field name, a member name in a body, or a GraphQL document |
| `unencoded-path-parameter`| A value put into the URL other than as a whole `{name}` segment filled from `path` |
| `string-built-graphql`    | A GraphQL document built from values rather than written as one fixed string |
| `lowering-failed`         | Lowering itself threw on this operation — a fault in the realm, not the declaration |

The decorator refuses several of these where the class is defined — a
reserved name, a base the def type does not carry,
a `links`, `html` or `label` it can't apply, an `output` on a card's `create`,
`update` or `delete` — so a module that declares one throws as
it evaluates, and author code rarely records them. Lowering checks
them again because a stored definition outlives the code that built it. A
`read` whose declaration carries findings serves every format data-only.
`lowering-failed` costs only the operation it hit: the entry stays stored,
invalid and with its `nonGrantable` kept, so its name never falls back to a
grantable built-in.

Three of these account for most first attempts:

**An operation binds only to the target card's own stored values.** A linked card
is a separate document with its own operations, so a write whose path crosses a
link is refused — change the other card with its own entry in a batch.

**Reading across a link requires that link to be `searchable`.** A filter reaches
a linked card's fields only when the link that gets there says so:

```ts
@field attending = linksTo(Clinician, { searchable: true });
```

**An `assert` over a computed or linked value needs `{ snapshot: true }`.** A
program reads the card's stored document, which holds a link's target as a
reference rather than as the linked card and holds no computed value at all, so
the values the check compares have to be gathered first. That costs reads, which
the author opts into rather than paying invisibly. There is no non-snapshot form
of that check.

**An append has no `instance()` in scope.** An append edits stored bytes without
ever assembling the document, which is the whole reason the behavior exists;
offering `instance()` would mean the read the operation avoids. `params()`,
`actor()` and `realmConfig()` work. An item that needs the card's own values
belongs on a `transform`.

In an `appendContainsMany` item this is caught as `instance-out-of-scope` when
the module is indexed. An `input` program is not read that way, so an
`instance()` inside one fails at invocation instead — in an `appendLine`, which
has no clause and composes its line there, that is the only form it takes.

## 5. Refusals a caller sees

Thrown as `OperationsError`, whose `detail` carries the sentence:

```ts
import { OperationsError } from '@cardstack/base/operations';

try {
  await this.ops.escalateRhythmEvent({ eventId, findings });
} catch (err) {
  this.refusal =
    err instanceof OperationsError ? (err.detail ?? err.message) : String(err);
}
```

| Code                       | Meaning                                                      |
| -------------------------- | ------------------------------------------------------------- |
| `assertion-failed`         | A precondition did not hold — carries the author's `message`  |
| `invalid-params`           | The payload does not satisfy `params`, or a marker cannot resolve |
| `invalid-operation`        | The declaration has findings, so there is no runnable form    |
| `unknown-operation`        | No operation of that name                                     |
| `operation-not-allowed`    | The target's def type does not carry that behavior            |
| `target-not-found`         | Nothing at the target's URL                                   |
| `target-not-indexed`       | Written but not yet indexed — waiting resolves it             |
| `target-errored`           | The target's index row is an error row                        |
| `actor-required`           | The operation reads the caller, or the realm names a policy and its permissions want someone, and the request authenticated nobody |
| `operation-not-permitted`  | The realm's permissions declined the caller and no policy grant admits the operation |
| `policy-predicate-failed`  | No grant admitted the operation and a policy predicate threw  |
| `conflicting-targets`      | Two members of a parallel group write the same file           |
| `version-conflict`         | A conditional write whose base version had moved              |
| `precondition-unverifiable`| A conditional write the realm could not decide                |
| `payload-too-large`        | Over the realm's ceiling for a card or file                   |
| `wrong-entry-point`        | Reached the operation core with a `query`, or sent a `callApi` in a read-only (`QUERY`) batch |
| `binding-not-approved`     | A `callApi` carrying a credential slot that no approval fills for this caller in this realm (never approved, or its key or grant was removed) — nothing was sent. The key's owner approves it in the secure window ([`api-keys`](../../api-keys/SKILL.md)) |
| `share-suspended`          | A slot filled from a workspace's share that is suspended (its owner lost write access, a writer suspended it, or its key was deleted) — nothing was sent; a direct writer resumes it or swaps a key in |
| `binding-needs-reapproval` | The operation sends something other than what was approved for a slot — nothing is sent until its key's owner reviews the change in the secure window |
| `interactive-use-not-approved` | A slotted `callApi` invoked from a card, the assistant or the CLI whose approval is for automations only — nothing was sent. The key's owner can allow it in the secure window's `approve` mode, under **On a schedule and when the card is opened** |
| `credential-rejected`      | The key a `callApi` slot sends can't be used. Either the service rejected it (it answered 401), after which calls with that key to that service aren't sent except a periodic retry; or a key that mints its tokens couldn't get one, and nothing was sent: an OAuth connection or a Google service account (see the Google recipe above), and `err.meta.reason` says why (`rejected`: the key's owner reconnects or replaces it; `needs-admin`: the OAuth client needs its administrator; `unavailable`: try later). Stop polling; see [`api-keys`](../../api-keys/SKILL.md) |
| `not-during-render`        | A `callApi` invoked while a card renders — nothing was sent   |
| `guard-refused`            | The realm server refused the `callApi`'s destination: not https, a private address, a request outside its declared destination, or a token endpoint such as Google's, which only the platform calls, so nothing was sent; or a redirect hop that was refused or one too many (the request had already reached the vendor) |
| `upstream-timeout`         | The outside service did not answer in time                    |
| `response-too-large`       | The outside service's response was larger than the realm server carries (10 MiB by default, counted after decompression). The card gets none of the body, never a truncated one; the error's `detail` names the host and the limit, and `err.meta.cap` is the limit in bytes, so ask the service for less (a smaller page, fewer fields) |
| `internal-error`           | Not the caller's — an unreadable definition, a failing executor, a policy that won't load |

An author writes the `assertion-failed` text, so write it as the sentence a user
should read: "That rhythm event is not open, so there is nothing to escalate."

A batch is all-or-nothing, so a refused batch answers one error and no results —
nothing was written, whichever entry was wrong. `OperationsError.entry` says
which: an index at the top level, or a path such as `[2].boxel:operations[0]` to
a member of a group.

`OperationsError.meta` holds the refusal's details a card can branch on, each
only on its own code: `reason` on `credential-rejected` from a key that mints
its tokens, and `cap` on `response-too-large`. It is always an object, so
`err.meta.reason` reads `undefined` rather than throwing on a refusal that has
none, such as a stored key the service answered 401 to. The realm's other
refusal details (which credential slot, the destination, which guard rule
refused it) are not on it; the `detail` sentence names what a user needs. The
type is `OperationsErrorMeta`, from `@cardstack/base/operations`.

```ts
if (err instanceof OperationsError && err.code === 'credential-rejected') {
  this.problem =
    err.meta.reason === 'unavailable'
      ? 'The service is having trouble. Try again in a few minutes.'
      : (err.detail ?? err.message); // names who fixes it
}
```

### Under a realm policy

In a realm that names a policy, what a caller the realm's permissions declined
is told turns on one thing: whether those permissions let them read the realm.
The same table holds through `operations()` (the `_operations` envelope) and
the card+json routes:

| Situation                                              | Caller who may read the realm                    | Caller who may not |
| ------------------------------------------------------ | ------------------------------------------------ | ------------------ |
| No grant holds                                         | 403 `operation-not-permitted`                    | 404 `target-not-found` |
| The target's def type does not carry the operation     | 405 `operation-not-allowed`                      | 404 `target-not-found` |
| No such operation, a declaration with findings, an unresolvable type, nothing at the URL | Its own refusal — 404 `unknown-operation`, 422 `invalid-operation`, 404 `target-not-found` | 404 `target-not-found` |
| A predicate threw and no other grant held              | 500 `policy-predicate-failed`                    | 404 `target-not-found` |
| The policy won't load or compile                       | 500 `internal-error`, "Policy unavailable"       | 500 `internal-error`, "Policy unavailable" |
| A create whose `meta.realmURL` names another realm     | 400 `invalid-params`                             | 404 `target-not-found` |
| A create naming its type by a relative module          | 400 `invalid-params`                             | 400 `invalid-params` |

A caller who may read the realm reaches the policy only by writing — their
reads are the permissions' to allow — so a policy that won't load is a 500 to
them on writes alone. A realm writer never reaches the policy at all.

**A caller who may not read the realm learns nothing about what exists from
the answer.** Every refusal that depends on what the realm holds — the target,
its type, the declaration, a grant, a predicate — resolution failures
included, answers the same bytes a target that isn't there does. A request malformed on its face
(a relative module, a bad envelope) and an unloadable policy are refused as
the table shows.
Over `_operations` that is `title: 'Not found'`, `detail: 'no such target'`,
and nothing of `meta` beyond `meta.entry`; over card+json it is the route's own
not-found. Until a write's grant is decided, anything else the realm would
answer about the write is masked the same way, unless the grant's predicate
holds against the card as stored: a card+json write's 400 for a body it can't
use, its 405, its 412 for a conditional write whose version moved, its 415.
A predicate that throws is hidden from such a caller behind that 404; the
policy's author finds it by explaining the decision, which answers
`predicate-threw` (see
[`realm-policy-authoring`](../../realm-policy-authoring/SKILL.md)), or as a
caller who may read the realm, who gets the 500.

**Timing is not concealed.** A target that isn't there is refused before any
grant is matched, while one refused because a matching grant's predicate
didn't hold had that predicate evaluated against it. A caller who measures
carefully can tell the two apart, so the bytes hide which cards exist and the
timing does not.

**Nobody signed in.** On the routes that consume the outcome of the realm's
permissions — the ones a grant can reach — in a realm that names a policy, a
request that authenticated nobody, where the permissions want someone, gets
401 `actor-required` as a JSON:API error, whatever the path names. Elsewhere, and in a realm with no policy, it
gets the realm's plain-text 401 `Missing Authorization header`.

**A relative `adoptsFrom` is refused** with 400 `invalid-params` through
`_operations` for every caller, realm owner included, and through a card+json
`POST` for every caller the realm's permissions decline: a card that isn't
stored yet has no location for a relative module to resolve against. Name the
type by URL or registered prefix.

**A card+json error body carries a status and a title, and no `code`.** Over
those routes the status is the whole answer.

[`realm-policy-authoring`](../../realm-policy-authoring/SKILL.md) §13 states the
same refusals from the policy author's side.

## 6. Access posture

**The realm's own read/write permissions come first.** Any caller who can write
the realm can invoke any mutating operation on it, a `nonGrantable` one
included; any caller who can read it can invoke any read the card carries,
except an `explain` or `validate`, which also need read on every other realm
they consult. An operation that failed to lower refuses every caller, realm
writers included: 422 `invalid-operation` for a caller who may read the realm,
and the not-found answer for one who may not (§5). A realm that names a policy is consulted only for what those
permissions declined: everything, for a caller with no permission on the
realm; writes, for one who may read it.

**A policy only widens.** It admits callers the permissions declined, one
operation and card type at a time, and never narrows what the permissions
allow. Writing one is
[`realm-policy-authoring`](../../realm-policy-authoring/SKILL.md).

**A caller who isn't signed in is admitted only by a grant that opts in.** For
such a caller `actor()` is `"anonymous"`, and a grant whose `where` names it
(`actor() == "anonymous"`) on an operation, a named one included (never a named
query), admits a visitor, rate-limited and blockable by the grant's own
`rateLimitRequests`, `rateLimitWindowSeconds` and `blocklist`. An anonymous
write is made as the user the grant's `actingUser` expression names. Every
other grant admits signed-in callers alone
([`realm-policy-authoring`](../../realm-policy-authoring/SKILL.md) §12).

**A write's predicate is judged under the write lock, against the state before
the write.** The card the grant reads is the one the write changes, as it
stands when the lock is taken — inside a batch, as the entries before it leave
it. So a caller a list admits can take themselves off that list, and a grant
on an operation that writes the list lets whoever it admits put anyone on it:
mark such an operation `nonGrantable` (§2). A create against a type is judged
by the card it would mint, after `fill` and `input` have run; a named create
anchored on an existing card is judged by that card.

**For a caller who may not read the realm, the realm mints every created
card's id.** A chosen path would tell them which paths hold a card. Their
`lid` still links the cards of one batch to each other and comes back beside
the minted id as `{ lid, id }`, but names no file, so a create sent again with
the same `lid` mints a second card. Their card+json `POST` targets the realm
root; one aimed at a directory beneath it answers 404. A caller who may read
the realm names their own cards, as any writer does.

**A grant reaches a write the same way on every route.** The card+json verbs,
`/_atomic` and card+source run the `create`, `update` or `delete` the card's
type declares for a caller a grant admits, as for a realm writer (§2): a grant
on a declared soft `delete` admits the `DELETE` too, and it withdraws the card.
A card+json write that side-loads cards in `included` is refused to a caller a
grant admits.

**An `output` projection shapes an operation's answer and nothing more.** A
field left out of one is still reachable through the card's plain read, its
stored source, or a search. A granted `read` serves the card's whole
representation, as the type's `read` declaration shapes it (§2 covers how far
its links reach). A granted `create` or `update` over card+json answers with
the whole card it wrote, unprojected, whatever `read` grant the caller holds,
and a `PATCH` that changes nothing still answers with it.
**Leave a value out because a consumer does not need it, never because a
caller may not have it.**

A card whose buttons carry real consequence should say so in its own visible
text.

## 7. Worked reference

`packages/experiments-realm/clinical/` is a realm driven entirely by named
operations: a program-guarded `transform`, an arithmetic one, a declarative
`assert` over a link collection, a named `create` that links back through
`instance('id')`, an `appendContainsMany` vitals log, base `LogFile`'s `record`
on a linked `.log` audit file, whose `input` program stamps the timestamp and
the actor, a create-and-link `atomic` batch, a parallel transfer across three
cards, and two saved searches rendered through
`@context.searchResultsComponent`.
`packages/experiments-realm/clinical/patient-record.gts` is the file to copy
from.
