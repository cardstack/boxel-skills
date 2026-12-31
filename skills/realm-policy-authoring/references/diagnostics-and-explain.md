# Realm Policy: Errors, Explaining Decisions & Authorization Infrastructure

## 9. When a policy is wrong

**The policy fails closed.** A policy the realm can't compile refuses every
caller its permissions decline. There is no fallback to an earlier version.

**An issue takes out the part it names.** A grant with an issue is inactive and
the rest of its rule applies; a rule with an issue is dropped and the other
rules apply. Each issue has a `code`, a `path` at the author's position
(`rules[1].grants[0].where`, or `""` for the whole card), a plain-language
`message`, and a `severity`:

| Code                                  | Severity | Part     | Means                                                                 |
| ------------------------------------- | -------- | -------- | --------------------------------------------------------------------- |
| `policy-card-missing`                 | inactive | card     | The index holds no card at the pointer                                 |
| `policy-card-unloadable`              | inactive | card     | The card's index row is an error, or its last visit failed            |
| `not-a-policy`                        | inactive | card     | The card isn't a `RealmPolicy`                                         |
| `invalid-rule` (at `rules`)           | inactive | card     | `rules` is present and isn't a list. A card with no `rules` compiles to a policy that grants nothing |
| `invalid-rule`                        | inactive | rule     | `targetType` lacks `module`/`name`, or `grants` isn't a list           |
| `unresolved-type`                     | inactive | rule     | The `targetType` resolves to no exported type                          |
| `invalid-grant`                       | inactive | grant    | The grant names no `operation`, or its `where` is neither a string nor `{ bxl, snapshot }` |
| `invalid-paths`                       | inactive | rule or grant | `paths` holds a prefix the path specifier refuses (§2). Recorded once for each such prefix, at `.paths`, and the whole rule or grant is out |
| `grant-paths-outside-rule`            | inactive | grant    | The grant's `paths` share no path with its rule's, so no target is under both (§3). The grant is kept, and `validate` marks it `admitsNothing: "outside-rule-paths"` |
| `grant-misses-declared-directory`     | warning  | grant    | A grant on a create that declares a directory, whose paths with its rule's don't cover the directory the realm resolves, so a caller who can't read the realm never creates through it (§4). Recorded at the grant's `.paths`, or at its `.operation` when only the rule's paths miss |
| `unknown-operation`                   | inactive | grant    | The type has no such operation (and every grant on `BaseDef`)          |
| `grants-invalid-operation`            | inactive | grant    | The operation is declared but failed to lower                          |
| `grants-authorization-infrastructure` | inactive | grant    | The operation is `nonGrantable`, or the rule's type is a `RealmPolicy` (§11) |
| `unresolved-type` (at `.operation`)   | inactive | grant    | An ancestor of the type has no readable definition, so whether it marks the operation `nonGrantable` can't be told |
| `invalid-predicate`                   | inactive | grant    | `where` is empty, doesn't parse, or breaks the `policy` profile (§6)   |
| `partial-match`                       | inactive | grant    | `where` calls a partial-match builtin (§6)                             |
| `unsnapshotted-policy-read`           | inactive | grant    | `where` reads a value its form can't (§8)                              |
| `policy-not-filterable`               | inactive | grant    | A `query` grant's `where` can't compile to a search filter (§7)        |
| `anonymous-not-base-operation`        | inactive | grant    | A `where` names `"anonymous"` on a named query, or on an operation whose base isn't eligible (§12). Recorded at `.where`; the grant is out for signed-in callers too |
| `invalid-grant-expression`            | inactive | grant    | An `actingUser`, `blocklist`, `rateLimitRequests` or `rateLimitWindowSeconds` that isn't a string, is empty, doesn't parse, or breaks the `policy` profile (§12) |
| `grant-expression-reads-target`       | inactive | grant    | A `blocklist` or rate-limit expression reads `instance()`, or any of the four reads `actor()` (§12) |
| `anonymous-write-without-acting-user` | warning  | grant    | A write grant whose `where` names `"anonymous"` has no `actingUser`, so it admits no visitor's write; it still admits signed-in callers (§12) |
| `anonymous-grant-reads-actor`         | warning  | grant    | A grant whose `where` names `"anonymous"` is on an operation whose program, template or output reads `actor()`, so it admits no visitor (§12). Recorded at `.operation` |
| `anonymous-grant-user-key`            | warning  | grant    | A grant whose `where` names `"anonymous"` is on a `callApi` that sends the caller's own key (`{{userKey}}`), which a visitor doesn't have, so it admits no visitor (§12). Recorded at `.operation` |
| `acting-user-never-used`              | warning  | grant    | An `actingUser` on a grant whose `where` never names `"anonymous"`, or on an operation that doesn't write (§12) |
| `grant-expression-wrong-type`         | warning  | grant    | An expression that is a single value of the wrong kind, such as `actingUser: "42"` or `rateLimitRequests: "\"lots\""` (§12) |
| `acting-user-from-submitted-card`     | warning  | grant    | A `create` grant whose `where` names `"anonymous"` has an `actingUser` that reads `instance()`, which on a create is the card the visitor sends, so the visitor picks who the card is created as (§12). Recorded at `.actingUser` |
| `grant-reaches-ungranted-type`        | warning  | grant    | A `read` or `query` answer carries cards of a type no rule grants a read of (§3) |
| `render-reaches-ungranted-type`       | warning  | grant    | A `query` grant's rendered rows draw on such a type                    |
| `module-not-granted`                  | warning  | grant    | A `read` or `query` grant on a type the realm defines, in a policy with no `readSource` grant on `TsFileDef` or `GtsFileDef` for the same kind of caller, so its callers can't load the code that renders the cards (§5). Also such a grant open to visitors when no code grant is open to visitors (§12), and one for signed-in callers where the only code grant is open to visitors alone |

A card-level issue makes the whole policy uncompilable, and every signed-in
caller the realm's permissions decline gets 500 (§13). A caller who isn't
signed in gets 401 `actor-required` instead (§12). The ten warnings keep their grant
live; every other code takes its part out.

### The reach warnings

A grant on a row covers the row's whole returned representation, and nothing
fails when that reaches further than the rule reads. The two reach warnings are
what say so. They are recorded where the policy compiles, from the definitions
of the types the closure crosses, so they cost no index pass and read no card;
a link added to one of those types is found the next time the policy
revalidates.

**`grant-reaches-ungranted-type`** is recorded against a `read` or `query`
grant whose document, under the `links` strategy that governs it, carries cards
of a type no rule lets a caller read. Its `path` is the grant's, and its
`message` names the **reaching type** (the rule's), the **reached type**, and
the **field path** the closure took (`lead.office`). Each reached type gets its
own issue.

- **The strategy that governs it.** A grant on a `read`-based operation is
  served under that operation's declaration — the type's own `read` unless it
  names another; a named query grant under that query's `links`.
  An ad-hoc `query` grant has no declaration, so it is always `full`. Only
  `full` assembles anything, so only a `full` document is walked.
- **What counts as granted.** A reached type is readable when a rule on it, or
  on an ancestor, keeps a `read`, a `readSource`, or a `query` that compiled a
  filter. A rule that only lets a caller write or delete the type doesn't count,
  and neither does a `query` grant that admits nothing. The config card and
  every policy card never count, even under a catch-all `CardDef` rule.
- **The grant stays live.** Plenty of realms reach across a link on purpose;
  the warning tells you the reach is there.

The fix goes on the **granted** side:

| The grant is                | To send only the links                                                    |
| --------------------------- | ------------------------------------------------------------------------- |
| `read`-based                | `links: 'ids'` on the granted operation's declaration                     |
| A named query               | `links: 'ids'` (or `'none'`) on that query                                |
| The ad-hoc `query`          | Grant a named query that declares `links: 'ids'` instead — the ad-hoc search can't be narrowed |

Or, to share the reached cards on purpose, add a rule that lets callers read the
reached type (never offered for a policy card, the config card, or a type
every card descends from). **A declaration on the reached type never helps**: a
card carried through a link is carried whatever its own type declares. Nor
does a narrower `where` on the grant: every card it does admit still carries
its closure.

**`render-reaches-ungranted-type`** is the same check over a `query` grant's
**rendered** rows. A search row carries its prerendered HTML, and a render
draws the card's links whatever `links` says, so `links: 'ids'` doesn't clear
it. Mark every format `unshareable` in the named query's `html`
(`card-operations-authoring` §2) — the check can't tell which formats draw the
link, so one left shareable keeps the warning — or grant such a named query in
place of the ad-hoc `query`, or change the type's templates so they don't draw
the linked cards. A `read` grant serves no rendering and never records it.

**Nothing warns about a computed value.** A computed field is part of the card's
own attributes, served under every `links` strategy, and it can derive from
linked cards no rule grants: a computed `headTeacherEmail` publishes a field of
a roster card to everyone who reads the classroom. A `read` declaration's
`output` can leave it out of that read, but it still reaches the caller in a
search row and in rendered HTML. Keep such a value off any type a grant reaches,
or accept that it is published with the card.

### Seeing the issues

- **The policy card's isolated view** validates the policy as the realm compiles
  it: a "not in force" alert when it won't compile, an "inactive" mark on each
  rule and grant an issue takes out, a warning mark on a grant that stays live,
  and an issues list. It re-checks after each index pass of the realms the
  policy reads. Embedded and fitted views don't.
- **The realm's config card** shows whether the policy its pointer names is in
  force, beside the `policy` field. It is the only place the pointer problems
  (`policy-card-missing`, `not-a-policy`) appear for a card that isn't there.
  Only a caller who can read the realm the pointer names, and every realm the
  compile read, sees it.
- **`validate`**, invoked on the policy card (or `validatePolicy` on the realm's
  config card), answers the same thing as data:

  ```json
  POST <policy card's realm>/_operations
  X-HTTP-Method-Override: QUERY
  Content-Type: application/vnd.api+json;ext="https://boxel.ai/ext/operations"
  Accept: application/vnd.api+json;ext="https://boxel.ai/ext/operations"

  { "boxel:operations": [
      { "op": "invoke", "boxel:name": "validate", "href": "https://school.example/org/policies/education" }
  ] }
  ```

  Its result lists `issues`, and `rules` — the rules and grants in force, each a
  `path`. A rule or grant missing from `rules` is inactive; a grant carrying
  `admitsNothing` (`"unfilterable"`, or `"outside-rule-paths"` for one whose
  paths miss its rule's) is kept but admits nothing. Only a caller who
  can read the policy card's realm, and every realm the compile read, may ask.
- **That gate covers the answers, not the realm's behavior.** Any writer of a
  realm may point it at a policy card in a realm they cannot read, and the
  realm then loads and applies that card on the server's own authority. Asking
  as a signed-in caller the realm declines, that writer can tell whether a
  compiling policy sits at the URL (a 500 against an ordinary refusal), and can
  exercise its grants against cards they control. So a policy's rules are not
  secret from other realms' writers, and §1 says what follows from that.

**An edit reaches the gate within seconds.** The compiled policy is
revalidated when the index of the policy card, or of a type its rules read,
moves, and at least every 5 s. Validate after each edit, then explain the
grant for a caller it should admit and one it shouldn't (§10).

## 10. Explaining a decision

A policy narrower than you meant produces refusals someone has to report. A
policy wider than you meant produces nothing at all. **`explain`** asks the
realm directly: for one caller, one card and one operation, it runs the target
realm's gate the way that invocation would, stops at the decision, and reports
how the gate reached it. Nothing is invoked, so explaining a `delete` deletes
nothing.

### Asking

Every policy card carries eight explain operations, all built on base `explain`.
Each is a separate declaration because a declared param is always required:

| Operation             | Asks about                                      | Params beyond the question |
| --------------------- | ----------------------------------------------- | -------------------------- |
| `explain`             | One card or file                                | —                          |
| `explainDraft`        | One card or file, against a draft               | `draft`                    |
| `explainSearch`       | What a search returns to the caller             | `search`                   |
| `explainDraftSearch`  | The same, against a draft                       | `search`, `draft`          |
| `explainListing`      | Each card on one page of a realm                | `list`                     |
| `explainDraftListing` | The same, against a draft                       | `list`, `draft`            |
| `explainUnstored`     | A card type at a path where nothing is stored   | `unstored`                 |
| `explainDraftUnstored`| The same, against a draft                       | `unstored`, `draft`        |

The question is three strings:

| Param       | Holds                                                                                   |
| ----------- | --------------------------------------------------------------------------------------- |
| `actor`     | The caller's Matrix user id, or `""` for a caller who isn't signed in                    |
| `target`    | The URL of a card or file. For a search, a listing or an unstored path, the URL of the realm |
| `operation` | The name the invocation would invoke: `read`, `rename`, `listMine`, …                    |

**Invoke it on the policy card the target's realm names**, in the policy card's
realm. The explain asks the gate of the realm that holds the target, so the
policy card and the cards it governs can sit in different realms.

The calls below are made against the school example realms, which ship in the
boxel repository at `packages/school-example-realm`: `school-org` holds the
roster and the policy card, and `school-education` holds the classrooms. Each
deployment links `school-education`'s `realm.json` to that policy card and fills
in the roster's Matrix ids, since both differ by environment. They are shown
mounted at `https://school.example/it-admin/`, which is a different place from
the illustrative realms the earlier sections use, with a different policy. Alice
teaches Room 204 and leads Room 205; Room 206 is Ben's alone. Why can't Alice
read Room 206?

```ts
import { operations } from '@cardstack/base/operations';
import { RealmPolicy } from '@cardstack/catalog/realm-policy/realm-policy';

let explanation = await operations<typeof RealmPolicy>(policy).explain({
  actor: '@alice:school.example',
  target:
    'https://school.example/it-admin/school-education/classrooms/room-206',
  operation: 'read',
});
```

Over the wire it is an entry in an `_operations` request to the policy card's
realm, sent as `QUERY` the way `validate` is (§9), and its answer is that
entry's result:

```json
POST https://school.example/it-admin/school-org/_operations
X-HTTP-Method-Override: QUERY
Content-Type: application/vnd.api+json;ext="https://boxel.ai/ext/operations"
Accept: application/vnd.api+json;ext="https://boxel.ai/ext/operations"

{ "boxel:operations": [
    { "op": "invoke", "boxel:name": "explain",
      "href": "https://school.example/it-admin/school-org/policies/education",
      "data": {
        "actor": "@alice:school.example",
        "target": "https://school.example/it-admin/school-education/classrooms/room-206",
        "operation": "read"
      } }
] }
```

Asked by the IT admin, who reads both realms, the realm answers:

```json
{ "atomic:results": [ {
    "actor": "@alice:school.example",
    "target": "https://school.example/it-admin/school-education/classrooms/room-206",
    "operation": "read",
    "acl": { "read": false, "write": false },
    "decision": "denied",
    "reason": "predicate-false",
    "refusal": { "status": 404, "code": "target-not-found" },
    "rules": [
      { "targetType": { "module": "https://school.example/it-admin/school-code/classroom", "name": "Classroom" },
        "path": "rules[0]",
        "grants": [
          { "path": "rules[0].grants[0]",
            "where": "(.teacherIds | any(. == actor())) or (.leadTeacherIds | any(. == actor()))",
            "tier": "stored", "outcome": "did-not-hold" }
        ] }
    ]
} ] }
```

Only the `read` grant is listed: a rule's `grants` holds the grants that name
the operation asked about, so the rule's `appendActivity` grant doesn't appear.
The same question about Room 204, whose `teacherIds` list Alice, answers
`allowed`, `granted`, the grant's `outcome` as `held`, no `refusal`, and
`"admittedBy": { "rule": 0, "grant": 0 }`.

The policy card's isolated view asks the same questions from its **Explain a
decision** panel: one card, a search, every card in a realm, or a card type at
a path, each optionally against a draft.

### Explaining a path where nothing is stored yet

`explainUnstored` (and `explainDraftUnstored`, with a `draft`) asks about a
card type at a path, before anything is there: "could Alice create a
`BlogPost` in `blog/`?", or "could she update one at `blog/intro.json` once
it exists?". `target` is the realm, and `unstored` names the type and where:

| `unstored`                                    | Asks                                                              |
| --------------------------------------------- | ----------------------------------------------------------------- |
| `{ "type": <code ref> }`                       | A create, as the caller would make it naming no directory          |
| `{ "type", "directory": "blog/" }`             | A create in that directory                                         |
| `{ "type", "creationPath": "blog/my-post" }`   | A create at that creation path (§4)                                |
| `{ "type", "path": "blog/intro.json" }`        | Any other operation, on a card of the type at that path            |

Name at most one of `directory`, `creationPath` and `path`. A create named by
`path`, or another operation named by `directory` or `creationPath`, is
refused with 400 `invalid-params`, as is a `path` that resolves outside the
target's realm.

- **A create is placed the way the create would place it** for the actor
  (§4), then judged at that path. The answer carries `placement`: `path` (the
  file, or the directory where the realm picks the id), `kind` (`file` or
  `directory`), `from` (`default`, `directory`, `creation-path` or
  `declared-directory`) and, for a declared directory, `setting: { name, set }`.
  A placement the create would refuse answers `denied` / `not-resolved` with
  that refusal: 409 for a taken path, 403 for a creation path the actor may
  not name, 400 for a bad one or a declared directory the create refuses.
- **Any other operation, at a path where a card is stored**, is answered as an
  explain of that card.
- **Where nothing is stored**, each rule is matched by type and paths. A grant
  with no `where`, or one whose `where` reads nothing of the card, decides as
  usual. A grant whose `where` reads the card can't be decided yet: its
  `outcome`, and the answer's `decision` and `reason` where nothing else
  admits, are `depends-on-card`.

A plain create can only be explained this way. A named create invoked on an
existing card (`appendActivity` on a classroom) is explained with `explain` on
that card, since its target is that card.

### Who may ask

- **The caller needs read on both realms**: the policy card's and the target's.
  Read is the whole requirement, not ownership. A reader of both may explain any
  actor, themselves included, and learns that actor's standing in the target
  realm's permissions (`acl`), which the realm's permissions listing shows only
  to its owners.
- **The caller is judged by their own session.** A revoked session, or one
  delegated to the policy card's realm alone, asks as nobody.
- **No grant reaches it.** Every explain operation is `nonGrantable` (§11). A
  grant naming `explain` on a `RealmPolicy` rule records
  `grants-authorization-infrastructure`. On a rule for any other type,
  `CardDef` included, it records `unknown-operation`, because only a policy
  card declares `explain`. Either way the grant is inactive, so a caller who
  reaches the policy card's realm only through a grant can't explain anything,
  their own access included.

How each refusal reads:

| Situation                                                                 | Answer                                         |
| ------------------------------------------------------------------------- | ---------------------------------------------- |
| The caller can't read the policy card's realm | That realm's own refusal before explain runs: 404 `target-not-found` where the policy card's realm names a policy of its own, its permissions' 403 where it doesn't. Either way the same bytes whatever the question asks about |
| The caller can't read the target's realm, the session is revoked or delegated, the target doesn't exist, its realm isn't served here, or its realm is archived | 404 `target-not-found`, the same bytes in every case |
| The request sends no credentials                                          | 401 before explain runs (`actor-required` where the policy card's realm names a policy) |
| The target's realm doesn't name this policy card                          | 422 `policy-not-in-force`                      |
| A draft names a type in a realm the caller can't read                     | 403 `operation-not-permitted`, refused whole   |
| The question is malformed, or asks about more than 100 decisions          | 400 `invalid-params`                           |

A caller who can't read the target's realm learns nothing from an explain about
which cards exist there.

### What it answers

The answer is a `PolicyExplanation`, the object `explain(…)` resolves to:

| Field        | Holds                                                                                    |
| ------------ | ---------------------------------------------------------------------------------------- |
| `actor`, `target`, `operation` | The question as the realm read it. `actor` is `null` for `""`          |
| `acl`        | `{ read, write }`: what the target realm's own permissions allow the actor               |
| `decision`   | `allowed`, `denied`, `failed` (deciding faults, and the invocation would answer 500), or `depends-on-card` (an unstored path, decided by the card that will be there) |
| `reason`     | Why, from the table below                                                                 |
| `refusal`    | `{ status, code }` exactly as the actor would receive it. Absent when allowed            |
| `rules`      | Every rule whose `targetType` is the target's type or an ancestor, in policy order: `targetType`, `path`, `paths` where the rule has a path limit, and `grants`, the rule's grants that name the operation. A rule governing the type with no grant for the operation is listed with `grants: []` |
| `admittedBy` | `{ rule, grant }`: the grant that admitted it, where one did                              |
| `draft`      | `{ issues }`, when answered against a draft                                              |
| `search`     | What the policy composes into a search, when a search was asked about                   |
| `placement`  | Where a create would store its card, for a create asked about with `unstored`            |
| `anonymous`  | For `actor: ""`: `platformLimit` (`{ requests, windowSeconds }`), the rate limit a grant counts visitors against where it sets none (§12). Each grant's own limit and blocklist are on the grant |

**`admittedBy` indexes the explanation, not the policy.** `{ "rule": 0,
"grant": 0 }` is the first grant listed in the explanation's first rule. That
grant's `path` (`rules[2].grants[1]`) is where it sits in the policy card, in
the same form a policy issue's `path` takes.

**`refusal` is what the actor sees, not what the asker sees.** An actor who
can't read the target's realm is refused with 404 `target-not-found` whatever
the reason; `reason` still says why. Over a card+json route, the actor sees only
the status (§13).

Each listed grant carries its `path`, its `paths` where it has a path limit, its `where` as written (absent for an
unconditional grant), the `tier` its predicate reads (`stored`, or `snapshot`
for one marked `snapshot: true`, which is checked against the index's copy of
the card, §8), and an `outcome`. For `actor: ""`, a grant whose `where` names
`"anonymous"` also carries `anonymous`, each of its expressions as written and
what it produced (one whose named operation reads `actor()` opens nothing, so
it carries only its issue):

| `anonymous.…` | Holds                                                                     |
| ------------- | ------------------------------------------------------------------------- |
| `actingUser`  | Write grants only. `expression`, and either the `user` it resolves to or a `failure`: `expression-failed`, `not-a-matrix-id` or `no-write`. An expression that reads `instance()` shows only `expression` where the gate didn't get as far as the card |
| `blocklist`   | `expression`, and the `entries` it produced, or `invalid` (what isn't an address or range) or `failed` (why it produced nothing). Either of those closes the grant to every visitor, and the gate leaves it out |
| `rateLimit`   | `requests` and `windowSeconds` the grant counts visitors against, `requestsFrom` and `windowSecondsFrom` (`grant` or `platform`), and `requestsExpression` / `windowSecondsExpression` where it has them |

A grant also carries `issues`, the policy issues recorded at its path, such as
`anonymous-grant-reads-actor` (§9). A grant an issue made inactive isn't
listed at all. Its `outcome`:

| `outcome`       | Means                                                                          |
| --------------- | ------------------------------------------------------------------------------ |
| `unconditional` | No `where`; the grant admits outright                                          |
| `held`          | The predicate evaluated to `true`                                              |
| `did-not-hold`  | It evaluated to anything else                                                  |
| `threw`         | It threw (§6)                                                                  |
| `outside-paths` | The grant's paths, or its rule's, don't cover the target's path, or where a create would store its card, so the gate set it aside without evaluating it |
| `depends-on-card` | Asked about an unstored path: the grant's type and paths match, and its `where` reads a card that isn't there yet |
| `not-evaluated` | The gate decided without it: an earlier grant admitted, or a refusal came first. On a search, every grant whose `where` reads the card |

| `reason`                       | Means                                                                       |
| ------------------------------ | --------------------------------------------------------------------------- |
| `acl`                          | The realm's own permissions allow this, so the policy isn't consulted and `rules` is empty |
| `granted`                      | A grant admits it                                                           |
| `no-grant`                     | No rule for the target's type grants this operation                          |
| `outside-paths`                | Grants for the operation match the type, but none has both its own and its rule's paths covering the target, or where a create would store its card |
| `predicate-false`              | Grants for the operation matched, and none of their predicates held          |
| `predicate-threw`              | A predicate threw and no other grant held (`decision: failed`)               |
| `non-grantable`                | The operation is `nonGrantable` on the type or an ancestor, or is an explain or a validate |
| `query-lane`                   | The operation is built on `query`; see below                                  |
| `authorization-infrastructure` | The target is the realm's config card or its policy card, a create would store its card at one, or the operation reads, writes or mints a policy card (§11) |
| `unmatchable-target`           | No rule can match: a card whose index row is an error, a file for anything but `readSource`, a path that holds nothing, or a path the realm ignores |
| `not-resolved`                 | The target doesn't carry the operation; `refusal` says how it's refused      |
| `actor-required`               | `actor` is `""`, the permissions don't let an anonymous caller in, and no grant whose `where` names `"anonymous"` opens the operation: 401 (§12) |
| `reads-actor`                  | `actor` is `""`, and the operation, as the target's type declares it, reads `actor()`, so no anonymous grant applies: 401 (§12) |
| `policy-unloadable`            | The realm can't load its policy (`decision: failed`)                         |
| `depends-on-card`              | Asked about an unstored path, no grant admits whatever the card, and one whose `where` reads the card matches its type and paths |

**An operation built on `query`, explained on a card, answers `query-lane`**,
with no rules: a query isn't invoked on a card, and its grants are judged by
the search it's named in. Explain the search instead, with `explainSearch`. A
query that is `nonGrantable` on the type or any ancestor answers
`non-grantable`, even where a subtype redeclares it without the flag. A caller
who can read the realm answers `acl`.

The answer doesn't say what to change. A `draft.issues` entry has the same
shape as a policy issue; §9 says what each code means.

### Explaining a search

`search` names the search the way its request would, and `target` is the realm
it runs in:

| The search            | `operation`             | `search`                                  |
| --------------------- | ----------------------- | ----------------------------------------- |
| A named query         | Its name (`listMine`)   | `{ "on": <type that declares it>, "params": { … } }`, `params` optional |
| An ad-hoc search      | `query`                 | `{ "filter": <the filter it sends> }`     |

A search refuses nobody it can run for; it returns rows, or none. So `denied`
on a search means the search has no rows, and carries a `refusal` only where
the search itself would be refused:

| `decision` / `reason`        | The search                                                                |
| ---------------------------- | ------------------------------------------------------------------------- |
| `allowed` / `acl`            | Runs unscoped: the actor can read the realm                               |
| `allowed` / `granted`        | Runs narrowed by the grants that admit it                                 |
| `denied` / `no-grant`        | Returns nothing: no grant on its operation compiled a filter, or each one settled for the actor didn't hold |
| `denied` / `non-grantable`   | Returns nothing: a grant compiled, and a declaration keeps the query out of every policy |
| `denied` / `not-resolved`    | Is refused as sent: no such named query, or a filter the search grammar rejects. `refusal` is the search's own |
| `denied` / `actor-required`  | Is refused 401: `actor` is `""`, the realm's permissions want someone, and the policy opens the search's operation to no visitor |
| `failed` / `policy-unloadable` | Fails: the realm can't load its policy                                  |

The answer's `search` holds `operation`; `types`, the types whose rules count
(the declaring type, or each type the filter anchors to; empty when the filter
anchors to none, so nothing can grant it); `filter`, the search's own filter as
the realm runs it; `fragment`, what the policy adds, so the search runs
`{ "every": [filter, fragment] }`; and `index`. Each listed grant carries
`filterable: true` or `false`. A grant with `filterable: false` is one that
records `policy-not-filterable` (§7). A grant whose `where` reads nothing of the
card was settled for the actor, and carries that `outcome` (`held`,
`did-not-hold` or `threw`); every other grant with a `where` is
`not-evaluated`.

**A search is as fresh as the index.** `index.pending` counts the index passes
yet to land, and `index.oldestPendingMs` how long the oldest has waited. Until
they land, the search answers from the cards as they were, while an explain of
the same card answers from it as stored. `{ "pending": 0 }` means the index has
caught up.

### Explaining every card on a page

`list` is `{ "on"?: <type>, "page"?: { "number"?, "size"? } }`, and `target` is
the realm. It explains each card on one page of the realm's cards, of `on` and
its subtypes or of every type, ordered by URL, each as its own question. The
answer is `{ explanations, page: { number, size, total } }`, plus `draft` once
when answered against a draft. A card deleted while the page is read is left
out.

**One request explains at most 100 decisions.** `size` defaults to 100 and may
not exceed it. The cap counts every explain in a batch together: a listing
counts its `size`, and any other explain counts one. So a hundred single
explains pass, and two listings of 60, or a full page and one more explain, are
refused whole with 400 `invalid-params` before anything is explained. Page
through the rest with `page.number`.

### Against a draft

The `draft` param is a policy document: an object holding the `rules` a
`RealmPolicy` card holds, as in its `data.attributes`. A whole card document
(`{ "data": … }`) is refused with 400 `invalid-params`.

- **The draft is compiled in memory, for this answer alone**, in place of the
  card the target's realm names. Nothing caches it or serves it, the policy in
  force doesn't change, and a predicate that throws in it isn't logged as the
  realm's fault. A relative `targetType` module resolves against the card in
  force.
- **It rides the explain of the card in force.** Invoke `explainDraft` (or its
  search and listing forms) on the policy card the target's realm names. A
  separate draft card that no realm names answers 422 `policy-not-in-force`
  for its own explain, draft or not.
- **The answer carries `draft.issues`**: what compiling the draft recorded, in
  the shape of the policy's own issues (§9). An empty list means it compiled
  cleanly. A grant an issue takes out is missing from `rules`, and a draft with
  a card-level issue answers `failed` / `policy-unloadable` for every question
  the policy would decide; an actor the realm's permissions admit still gets
  `allowed` / `acl`, and an operation that doesn't resolve still gets
  `not-resolved`.

**Before widening a rule, explain the draft.** Edit the rules as a draft,
explain the cases you care about — a caller the change should admit, one it
shouldn't, and the searches and listings it touches — then save the rules onto
the card in force, or onto a new card and repoint the realm at it (§1). The
panel's draft starts from the card's own rules.

## 11. Authorization infrastructure

Some cards decide who may do what. No grant reaches them:

- **The realm's config card** (`realm.json`) and **the card its `policy` names**:
  no grant reads, writes, or source-reads them, under any operation name.
- **Every `RealmPolicy` card, and every subtype's**, whether or not any realm
  names it: no grant reads, writes or creates one. Every grant on a rule whose
  type is `RealmPolicy` (or a subtype), `query` included, records
  `grants-authorization-infrastructure`.
- **Every policy-scoped search** leaves out the config card and every policy
  card.
- **An operation declared `nonGrantable`** — on the type or anywhere up its
  chain — can't be granted; a grant naming it records
  `grants-authorization-infrastructure`. A subtype that redeclares it without
  the flag doesn't make it grantable. A flag on a *subtype* is different: a
  grant on the supertype records nothing, and the realm refuses the operation
  invoked on one of the subtype's cards. A search through the supertype is
  judged by the supertype and its ancestors, so the subtype's cards can still
  come back in it. `explain` and `validate` are always
  `nonGrantable`. Mark a card's own operation this way when the card holds
  authorization — a field a predicate reads to decide access:

  ```ts
  @operation static addTeacher = {
    base: 'transform',
    params: { teacherId: StringField },
    append: { to: 'teacherIds', value: params('teacherId') },
    nonGrantable: true,
  } satisfies OperationDeclaration;
  ```

**These refusals cover an operation invoked on one of these cards, not a card
carried inside another's answer.** A granted `read`, or a row a `query` grant
admits, is served with its whole link closure. If a granted type links to the
config card or a policy card, every caller the grant admits receives that card
— the policy's whole rule list — in `included`. The realm records
`grant-reaches-ungranted-type` against such a grant (§9). Don't link to these
cards from a granted type, or declare a narrower `links` on the read or the
named query that serves it.

Only the realm's own writers can change these cards. **Keep the field a
predicate reads out of reach of the grant it authorizes**: a grant that lets a
teacher `update` a classroom whose `teacherIds` admits them lets them add
anyone to it. Grant a named operation that writes only what the caller should
change, and mark the authorization-bearing write `nonGrantable` (§14).
