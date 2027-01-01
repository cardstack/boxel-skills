# Realm Policy: Unauthenticated / Anonymous Callers

## 12. Callers who aren't signed in

A grant admits only signed-in callers unless its `where` names the caller who
isn't: "anyone may read the published articles", "anyone may submit
feedback". For such a visitor, `actor()` is `"anonymous"`.

### Opting a grant in

```json
{ "operation": "read", "where": "actor() == \"anonymous\" and .status == \"published\"" }
```

- **Off by default.** A grant whose `where` never names `"anonymous"` never
  admits a visitor: one with no `where`, one with `where: "true"`, and one
  whose `where` would hold for anybody (`.status == "published"`) included. So
  a grant written for signed-in callers never starts admitting everyone.
- **Naming is comparing `actor()` with `"anonymous"`** in a way that can hold
  for a visitor: `actor() == "anonymous"`, `"anonymous" == actor()` or
  `NOT(actor() != "anonymous")`. A card field compared with that text
  (`.status == "anonymous"`) names no caller, and `actor() != "anonymous"` only
  ever keeps visitors out, so neither opens the grant. Write the text in double
  quotes, as every BXL string is.
- **The grant still admits signed-in callers** the realm's permissions decline,
  evaluated with their own `actor()`, for whom `actor() == "anonymous"` is
  false. `OR(actor() == "anonymous", .ownerId == actor())` admits visitors and
  the card's owner.
- **Admitting everyone is two grants**, one naming `"anonymous"` and one for
  signed-in callers:

  ```json
  { "operation": "read", "where": "actor() == \"anonymous\" and .status == \"published\"" },
  { "operation": "read", "where": ".status == \"published\"" }
  ```
- **Eligible: an operation whose base is `read`, `readSource`, `create`,
  `update`, `delete`, `transform`, `appendContainsMany` or `appendLine`**,
  under its own name or a named one the type declares (`rename`,
  `submitFeedback`), plus the ad-hoc `query`. A `where` naming `"anonymous"`
  on a named query (`listMine`) records `anonymous-not-base-operation`, and
  the grant is inactive for signed-in callers too.
- **A `callApi` is eligible when it sends no key or only shared ones**
  (`{{apiKey}}`). The grant decides where visitors can use a shared key; a
  shared key serves them only where its owner also allows anonymous use on
  the key itself (when adding it, or from the key's page), and visitors are
  then limited by address and, where the key's owner set them, by the key's
  daily or monthly anonymous cap ([`api-integrations`](../../api-integrations/SKILL.md) §2).
  Sharing or swapping a key into the workspace makes no choice: with the
  grant in place, visitors will use any key shared there, so a key that
  doesn't allow anonymous use isn't shared or swapped in. A key already
  shared when the grant is saved serves visitors if it allows anonymous use,
  and otherwise they are asked to sign in, so saving such a grant asks first:
  see [Saving a grant that opens shared keys](#saving-a-grant-that-opens-shared-keys). One with a
  `{{userKey}}` slot sends the caller's own key, which a visitor doesn't
  have: a grant naming `"anonymous"` on it records `anonymous-grant-user-key`
  and admits no visitor, and still applies to signed-in callers.
- **Prefer a named operation for a visitor's write.** It states exactly what a
  visitor may do, such as "submit this form", where a raw `update` lets them
  write any field (§14). A named operation is one invocation of its base: one
  write, counted once, made as the grant's acting user. Visitors reach it
  through `_operations`; a card+json verb runs only the `create`, `update` or
  `delete` it is named for.
- **An anonymous `query` grant must compile a filter** (§7). One that records
  `policy-not-filterable` opens search to nobody. It compiles twice: once with
  `actor() == "anonymous"` false, for signed-in callers, and once with
  `actor()` as `"anonymous"`, for visitors.

Beside `where`, a grant carries four BXL expressions that only a visitor's
request uses (below): `actingUser`, `blocklist`, `rateLimitRequests` and
`rateLimitWindowSeconds`. Each is a string of BXL, parsed under the `policy`
profile (§6), and may read the governed realm's settings
(`realmConfig("key")`), a field of the policy card (`policy("field")`), or be
written out as a constant.

### Saving a grant that opens shared keys

A save that opens a `callApi` with a shared key to visitors, where keys are
already shared into the governed workspace and approved there for use when a
card is opened, needs confirming. That is a save of the policy card a
workspace names (including creating the card a workspace already names), or
of the workspace's `realm.json` pointing at another one, from any surface: the
card editor, the code editor, the AI assistant, `boxel file write` or `boxel
realm push`/`sync`. The realm refuses it with 409
`policy-opens-shares-to-anonymous`, listing each such share: whether its key
allows anonymous use, and the operations. Someone who writes the workspace is
also shown each key's label and owner; someone who only writes the policy card
(it can live in another workspace) is shown how many keys, not which.

- **In Boxel**, the save opens a dialog listing the keys visitors will start
  using, and the keys that will refuse them until their owners allow it.
  **Save** saves it; **Don't save** leaves the policy as it was, the save
  reports as failed, and the next save of the change asks again.
- **From the CLI**, on a profile signed in with Matrix (one signed in with
  OAuth is refused before this, §1), the list is printed and a terminal is asked;
  `--confirm-shared-keys` saves after printing it, and without a terminal the
  write is refused, naming the flag.
- **The confirmation covers exactly the list shown.** A share bound, or a
  key's setting changed, before the save lands makes a new list, which is asked
  about again.
- **Each listed key's owner hears about it** on their keys page the next time
  they open it. The owner of a key that already allows anonymous use is told
  that visitors now use it in the workspace. The owner of a key that doesn't
  is asked to approve anonymous use: they can allow it for the key and set an
  optional cap, or decline. Declining leaves the key refusing visitors there,
  and the same request isn't made again.

A save that opens nothing new to visitors, or opens only operations no share
is approved for when a card is opened, saves as any other.

**As the AI assistant**, write the policy as asked; Boxel shows the person the
dialog, and only they confirm it. Say in your reply which shared keys the
change lets visitors use now, and that the owners of the others will be asked
to approve anonymous use on their keys page. When a write fails because the person chose **Don't save**,
report that the policy wasn't saved; if they then ask you to save it, write it
again and Boxel asks them again.

### Scoping an anonymous grant

A named operation whose program, template or output reads `actor()` can't be
run by a visitor. A grant naming `"anonymous"` on one records
`anonymous-grant-reads-actor` as a warning at its `operation`, opens nothing to
visitors, and stays live for signed-in callers. A subtype that redeclares an
opened operation so that it reads `actor()` admits no visitor to the subtype's
cards, while the grant still serves the parent type's cards. Explaining that
subtype's refusal with `actor: ""` answers reason `reads-actor`. Where the
rule's own type reads `actor()`, the policy opens the operation to no visitor,
and the reason is `actor-required`. Scope an anonymous grant by what the card
holds:

| Means                              | `where`                                             |
| ---------------------------------- | --------------------------------------------------- |
| Published articles only            | `actor() == "anonymous" and .status == "published"` |
| Open tickets only, on an `update`  | `actor() == "anonymous" and .status == "open"`      |
| Every card the rule's type covers  | `actor() == "anonymous"`                            |

A visitor-wide grant on `CardDef` opens every card in the realm. Name the
narrowest type, and scope by the card wherever one card differs from another.

**A visitor receives everything a granted row carries** (§3, §9): a granted
`read` or a row a `query` grant admits arrives with its whole link closure in
`included`, and a search row with its prerendered HTML, which draws the linked
cards too. So opening a type to visitors also shows them every card its rows
link to, including cards no anonymous grant opens. Heed the reach warnings on
an anonymous grant. A named query with a narrower `links` can't be opened to
visitors, so for search the fix is the type itself: open only types whose
links are safe to show, or declare `links: 'ids'` on the type's `read` for a
direct read.

### Acting users for writes

Every anonymous write, through a base operation or a named one built on a
write, is made **on behalf of the user the grant's `actingUser` names**. It is
a BXL expression that produces a Matrix user id:

| Source                          | `actingUser`                     |
| ------------------------------- | -------------------------------- |
| A setting in the realm's `config` | `realmConfig("submitter")`     |
| Written out                     | `"@writer:example.com"`          |
| A field of the policy card      | `policy("writer")`               |
| A user the target card names    | `instance().owner` (never on a `create`) |

```json
{ "operation": "create", "where": "actor() == \"anonymous\"", "actingUser": "realmConfig(\"submitter\")" }
```

```json
"config": { "submitter": "@feedback-bot:school.example" }
```

- **Only a visitor's write uses it.** A signed-in caller's writes are made as
  themselves, and reads never use it. An `actingUser` on a grant whose `where`
  never names `"anonymous"`, or on an operation that doesn't write, records
  `acting-user-never-used` as a warning.
- **A write grant naming `"anonymous"` with no `actingUser` records
  `anonymous-write-without-acting-user`** as a warning. The grant stays live
  for signed-in callers and admits no visitor's write. One expression per grant
  is enough: an invocation writes only its one target, or the one card a create
  mints.
- **It is evaluated at every write.** It must produce a Matrix user id, and
  that user must hold write on the realm's own permissions. When it doesn't,
  the grant admits no visitor's write, and the visitor gets the 401 unless
  another grant admits it. The failure is one of:

  | Failure             | Means                                                                 |
  | ------------------- | --------------------------------------------------------------------- |
  | `expression-failed` | The expression produced no value, such as a `realmConfig` key the realm doesn't set |
  | `not-a-matrix-id`   | It produced something that isn't a Matrix user id, `"anonymous"` included |
  | `no-write`          | The user it names may not write the realm                              |

  Changing the setting or field it reads, or taking the user's write, takes
  effect on the next write, with no edit to the grant.
- **`instance()` is the card being written**: the stored card for an `update`
  or `delete`, the card being minted for a `create`. `instance().owner` makes
  a visitor's edit as the user the card names, so that user must hold write on
  the realm. On a `create`, that card is the one the visitor sends, so the
  visitor fills in `owner` and picks any of the realm's writers to write as.
  An `actingUser` that reads `instance()` on a grant that admits a visitor's
  `create` records `acting-user-from-submitted-card` as a warning; read the
  user from `realmConfig` or the policy card instead.
- **A constant of the wrong kind** (`"actingUser": "42"`) records
  `grant-expression-wrong-type` as a warning, and admits no visitor's write.
- **The write carries the acting user's identity**, wherever the realm records
  who wrote. It never brings realm-owner authority: `realm.json` and policy
  cards stay out of reach (§11), and no grant writes module source.
- **`actor()` is still `"anonymous"`, never the acting user.** A grant
  `where .ownerId == actor()` never lets a visitor edit the acting user's own
  cards.
- **A visitor writes through the card+json routes (`POST`, `PATCH`,
  `DELETE`) and `_operations`.** The `card+source` write and `_atomic` stay
  closed to visitors, whatever the grants say.
- **Name a dedicated account, not a person who edits the realm.** A visitor's
  write is indexed as the acting user's own, and that user's reads wait for
  visitors' writes to index as they wait for their own. A busy public form
  would slow its editor down.
- **Different grants can write as different users**: feedback as
  `realmConfig("feedbackWriter")`, sign-ups as `realmConfig("signupWriter")`.
  Each write in a batch is checked against its own grant's user, but the
  batch's index pass is credited to the first entry's.

**Where the user comes from decides who chooses it.** The acting user must
already hold write on the realm, so an `actingUser` can only hand visitors'
writes to one of the realm's writers. Who picks which writer differs by
source: a `realmConfig` setting is chosen by the realm's own writers, since
changing `realm.json` takes write on the realm; a constant or a `policy()`
field is chosen by whoever writes the policy card, which can live in another
realm (§1); and an `instance()` field is chosen by whoever wrote the card. On
an `update` or `delete` that is whoever last wrote the field, and on a
`create` it is the visitor. When the policy card's writers aren't the realm's,
read the user from `realmConfig`, and never read it from `instance()` on a
grant that admits a visitor's `create`.

A write grant's `where` is judged as every write's is: on the stored card
before the write, for an `update` or `delete`, and on the card being minted, for
a `create` (§4).

### Blocklists and rate limits

Each grant that names `"anonymous"` limits and blocks visitors by address,
with expressions of its own:

```json
{
  "operation": "read",
  "where": "actor() == \"anonymous\" and .status == \"published\"",
  "blocklist": "realmConfig(\"blockedIps\")",
  "rateLimitRequests": "realmConfig(\"visitorRequests\")",
  "rateLimitWindowSeconds": "60"
}
```

with the governed realm's `realm.json` holding:

```json
"config": { "blockedIps": "192.0.2.1, 10.0.0.0/8", "visitorRequests": 30 }
```

- **`blocklist`** produces the IP addresses and CIDR ranges the grant refuses:
  a comma-separated string (`"192.0.2.1, 10.0.0.0/8"`) or a list. Read it from
  a setting, `realmConfig("blockedIps")`; from the policy card,
  `policy("blockedIps")`; or write it out, as the JSON value
  `"\"192.0.2.7, 198.51.100.0/24, 2001:db8::/32\""`. Blank entries are
  dropped, so `""` blocks nothing. A range whose address has bits set below
  its prefix (`192.0.2.1/24`) isn't a range.
- **A blocklist fails closed.** An entry that isn't an address or a range, a
  value that is neither a string nor a list, or an expression that produces
  nothing (a `realmConfig` key the realm doesn't set) closes the grant to every
  visitor until it is fixed, since dropping it would let in the caller its
  author meant to keep out. Keep the setting in place, set to `""`, for a
  grant that blocks nobody.
- **`rateLimitRequests` and `rateLimitWindowSeconds`** produce whole numbers:
  how many requests one address may make through the grant in a window of
  that many seconds, `requests` from 1 to 1,000,000 and `windowSeconds` from 1
  to 86,400. Each one left out, or producing anything else (a number outside
  those bounds, a fraction, a string such as a `config` value written as
  `"30"`), is the platform's default for that half: 300 requests per 60
  seconds unless the server is configured otherwise. A grant's views show the
  limit it counts against, defaults included. A constant of the wrong kind
  (`"rateLimitRequests": "\"lots\""`) records `grant-expression-wrong-type` as
  a warning.
- **Each grant counts on its own**, per address; an IPv6 caller is counted by
  the `/64` their address is in. Two grants in a realm don't share a count. A
  request is charged to the grant that admitted it.
- **Only an admitted request counts.** A refused one costs the visitor nothing,
  and neither does a scoped stylesheet served with a card's markup.
- **A capability check counts once per pair it asks about**, charged before
  anything is checked, from the same budget as the visitor's reads. A check
  that doesn't fit in what's left of the window gets 429 whole, and answers
  nothing; one asking about more pairs than `requests` always does.
- **The address is the one the platform's proxy reports**, never a header the
  visitor sends. A visitor whose address can't be determined is refused.
- **Signed-in callers are never limited or blocked** by these expressions, and
  neither are the platform's own services, such as a prerender of your cards.
  Their requests are counted, not refused.

**A blocklist or rate limit can't read the target card, and no expression
reads `actor()`.** A `blocklist` or rate-limit expression calling `instance()`,
or any of the four calling `actor()`, records `grant-expression-reads-target`,
and the grant is inactive. They are settled once per request, before the card
it names is read:

- a blocked or over-limit address gets the same 401 or 429 whatever card it
  names, so the answer says nothing about whether a card exists or what it
  holds;
- a refusal costs the realm no card load;
- a search is checked and charged once, not once per card it finds.

`actor()` would always be `"anonymous"` there, so it would tell an expression
nothing. `actingUser` is settled for a write, once the card is known, so it
alone may read `instance()`.

**How a request is admitted.** The realm takes the grants that open what the
request runs to visitors, in policy order, and settles each one's blocklist
and limit for the visitor's address. Grants whose blocklist names the address,
or fails, drop out; with none left, the visitor gets the 401. For a request
that counts, grants whose budget for the address is used up drop out next;
with none left, the visitor gets 429. Only the grants left may admit the
request, judged by their `where` as any grant is.

An expression that doesn't parse, is empty, isn't a string, or breaks the
`policy` profile records `invalid-grant-expression`, and the grant is
inactive.

**`policy("field")` reads the policy card's own stored fields.** `RealmPolicy`
declares only `rules`, so a blocklist or acting user kept on the policy card
needs a subtype that declares the field, and the policy card adopts from it:

```gts
import { field, contains } from '@cardstack/base/card-api';
import StringField from '@cardstack/base/string';
import NumberField from '@cardstack/base/number';
import { RealmPolicy } from '@cardstack/catalog/realm-policy/realm-policy';

export class SitePolicy extends RealmPolicy {
  @field writer = contains(StringField);
  @field blockedIps = contains(StringField);
  @field visitorRequests = contains(NumberField);
}
```

A rate limit read from a field needs a `NumberField`: a `StringField` holding
`"30"` produces a string, and the platform's default applies.

### What visitors see

| Situation                                                   | Answer                                              |
| ----------------------------------------------------------- | --------------------------------------------------- |
| No anonymous grant admits the request, a matching grant's `where` doesn't hold, or the card is missing | 401 `actor-required`, the same bytes in every case |
| Every grant that would admit it blocks the visitor's address, or has a blocklist that fails | 401 `actor-required`, as above |
| The policy won't compile                                    | 401 `actor-required`, as above: a policy that won't compile opens nothing to visitors. Check its issues (§9) |
| The visitor is over the limit of every grant that would admit it | 429 `rate-limited`, with `Retry-After` in seconds; nothing is done |
| The limit can't be counted right now                        | 503 `rate-limit-unavailable`, with `Retry-After`; nothing is done |
| An anonymous create is admitted                             | The realm chooses the new card's id (§4)            |
| The realm is archived, and a grant admits the visitor      | 403 `archived`, as a signed-in caller is told; a visitor no grant admits still gets the 401 |
| A batch has an entry no grant admits                        | 401 `actor-required` for the whole batch; nothing is written |
| A batch would take the visitor over the limit               | 429 `rate-limited` for the whole batch; nothing is written |

**A write counts once, and a batch once per entry**, after the whole batch is
admitted and before anything is written, so a refused write costs nothing. A
batch is charged to the grant that admitted its first entry, and one with more
entries than that grant's `requests` is refused with 429 however long the
visitor waits, so set `rateLimitRequests` above the largest batch a visitor's
page sends.

A visitor never learns whether a card exists from a refusal: wherever a caller
who can't read the realm would get a 404, a visitor gets the 401 above, so a
card no grant admits, a missing card and a path the realm refuses all answer
alike, for reads and writes.

**Search.** An anonymous `query` grant narrows a visitor's ad-hoc `_search`
and `_federated-search` the way it narrows a signed-in caller's (§7). Only
grants whose `where` names `"anonymous"`, and whose blocklist and limit let the
visitor in, are composed, each with `actor()` read as `"anonymous"`. A named
query is never opened to visitors.

- **A search counts once**, in each realm it is scoped in. A search no grant
  scopes costs the visitor nothing.
- **A realm's own `_search`** answers 429 once the visitor's budget is spent
  through every `query` grant that would admit them.
- **In `_federated-search`**, each realm named answers for itself: one whose
  policy opens `query` to visitors serves the rows its grants admit, one whose
  policy doesn't, or whose grants all block the visitor, serves no rows, and
  one whose limits the visitor has used up is counted failed
  (`meta.incomplete: true`) while the others still answer. When none of the
  realms named that the visitor can't otherwise read admits them, blocked
  everywhere included, the whole search is 401, even if a public realm named
  beside them would have answered. A visitor's federated search may name only a few private realms (two by
  default); one naming more is 401. Archived realms are never asked.
- **A named query is 401 to a visitor** in a realm whose permissions don't
  already let anyone read, on its own `_search` too.

**Hiding a control that won't work.** `@context.canInvoke` answers for a
visitor too, so a public page can hide its submit button when `canInvoke`
answers `false`. Hide on `false`, never on `undefined` (`card-operations-authoring`
§3): a prerender, a pending check and a failed one all answer `undefined`, and a
page that gates on `true` serves visitors no button. In a realm whose
permissions don't already let anyone read, every pair a page asks about counts
against the visitor's limit, so a public page that gates thirty
controls spends thirty of it on each load. Ask only about the controls a
visitor can act on, and set `rateLimitRequests` with those checks in mind.

**A realm whose permissions already let anyone read** (`"*": ["read"]`)
answers anonymous reads on its permissions alone, without the policy or any
grant's limit or blocklist. A policy only widens (§3). A visitor's writes
there still need an anonymous grant, and are limited and blocked by it like
any other realm's.

**Explain a visitor's request** with `actor: ""` (§10). Where the policy opens
the operation to visitors, the gate judges the question against the grants
whose `where` names `"anonymous"`, and a write against the same acting-user
check the write itself gets. So does `canInvoke` for a visitor's write. A
question names no address, so a blocklist leaves a grant out only when it
can't be read, not because it lists addresses. The answer says what a visitor meets that a signed-in caller doesn't
(§10): `anonymous.platformLimit`, and on each grant naming `"anonymous"`,
`anonymous.actingUser` (the user a write grant's expression resolves to, or
`expression-failed`, `not-a-matrix-id` or `no-write`), `anonymous.blocklist`
(the entries it produced, or why it closes the grant) and `anonymous.rateLimit`
(the limit and where each half comes from). A visitor every grant turns away
for its acting user or blocklist answers `no-grant`. The policy card's
**Explain a decision** panel shows the same; leave the person empty to ask
about a visitor.

### Worked examples

**Published articles are public.** Visitors may open and list published
articles, and nothing else:

```json
{
  "targetType": { "module": "../article", "name": "Article" },
  "grants": [
    { "operation": "read",  "where": "actor() == \"anonymous\" and .status == \"published\"" },
    { "operation": "query", "where": "actor() == \"anonymous\" and .status == \"published\"" }
  ]
}
```

Both grants: a `read` grant puts nothing in search results, and a `query`
grant opens no card (§3). `status` must be a `StringField` for the `query`
grant to compile (§7). Check what a published article's `read` carries in
`included` (`grant-reaches-ungranted-type`, §9): a visitor receives all of it.
Signed-in callers the realm's permissions decline get neither grant; add a
`read` and a `query` without `actor() == "anonymous"` for them. Visitors also
need the code that renders an article: add a rule on `TsFileDef` granting
`readSource` with a `where` that names them (§5), or `validate` records
`module-not-granted` (§9).

**A public feedback form.** Visitors may submit `Feedback` cards, written as a
dedicated user, at a tighter rate than the platform's, from any address the
realm doesn't list:

```json
{
  "targetType": { "module": "../feedback", "name": "Feedback" },
  "grants": [
    {
      "operation": "create",
      "where": "actor() == \"anonymous\"",
      "actingUser": "realmConfig(\"submitter\")",
      "blocklist": "realmConfig(\"blockedIps\")",
      "rateLimitRequests": "5",
      "rateLimitWindowSeconds": "300"
    }
  ]
}
```

with the governed realm's `realm.json` holding:

```json
"config": { "submitter": "@feedback-bot:school.example", "blockedIps": "" }
```

and `@feedback-bot:school.example` holding write on the realm. Visitors can't
read what they submitted, since no grant opens `read`. The form's card hides its
submit button when `@context.canInvoke('create', Feedback, { realm })` answers
`false`, naming the realm because a visitor has no default writable realm.
