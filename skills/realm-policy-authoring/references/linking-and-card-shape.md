# Realm Policy: Linking, Card Shape, Grants & Create Lane

## 1. Linking a policy

The pointer is the `policy` string on the realm's `RealmConfig` card —
`realm.json`, `data.attributes.policy`:

```json
{
  "data": {
    "type": "card",
    "attributes": {
      "cardInfo": { "name": "Education" },
      "policy": "https://school.example/org/policies/education"
    },
    "meta": {
      "adoptsFrom": { "module": "@cardstack/base/realm-config", "name": "RealmConfig" }
    }
  }
}
```

| `policy` holds                                         | The realm                                                                                   |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------- |
| Nothing, `null`, or a blank string                      | Names no policy. Its permissions alone decide every request                                 |
| An absolute `http(s)` card URL                          | Is governed by that card                                                                    |
| A prefix-form id (`@cardstack/catalog/policies/…`)      | Is governed by that card, for a prefix the server maps to a realm                           |
| A relative path, an unmapped prefix, a non-`http(s)` URL, or a non-string | **Names no policy.** The value is dropped and the realm serves on its permissions alone |
| A well-formed id of a card that is missing, errored, or not a `RealmPolicy` | **Refuses every caller its permissions decline**: a 500 for a signed-in caller, the 401 `actor-required` for one who isn't (§9, §12) |

The last two rows are the trap. A typo in the *shape* of the pointer silently
removes the policy. A well-formed pointer to the wrong card fails closed.

- **The policy card may live in another realm**, including one nobody the
  governed realm serves can read. The realm reads it from the server's index
  on its own authority, so the card must be indexed on the same server, without
  error. A pointer into a realm the server doesn't serve reads as
  `policy-card-missing`.
- **Repointing takes effect at once.** The pointer is read from `realm.json` on
  disk. Settings a predicate reads with `realmConfig()` follow the index pass of
  `realm.json`, so they can trail a direct file edit briefly.
- **A published realm names no policy.** Publishing strips `policy` from the
  published copy of `realm.json`; the published realm answers on its own
  permissions. The source realm keeps its pointer.

**Any writer of the realm can repoint it** (except through an OAuth
connection, below) — at another policy, at none, or at
a policy card in a realm they cannot read. The realm applies whatever it names
on the server's authority. So the policy constrains callers the realm's
permissions decline; it does not constrain the realm's own writers, and a
realm writer can learn whether a compiling policy sits at a URL (a 500 against
an ordinary refusal) and exercise its grants against cards they control. A
policy's rules are not secret from the writers of other realms on the server.
**Never put a value that must stay secret in a predicate.**

### From a boxel-cli profile signed in with OAuth

This applies only when you change a realm through boxel-cli. `boxel profile
list` shows how the active profile signed in (`Sign-in: OAuth`, or `"signIn"`
under `--json`).

A profile signed in with OAuth can't change what a realm's policy admits,
whatever its permissions. The realm refuses with 403 ("An app connected with
OAuth may not change …") any write that:

- creates, changes or removes a `RealmPolicy` card in any realm, or the card
  the realm's `policy` names, whatever its type;
- changes `realm.json`'s `policy`, `config` or type, or removes `realm.json`;
- changes anything in a `realm.json` whose type is a `RealmConfig` subclass.

`realm.json`'s other fields, such as its name, icon and `hostRoutingRules`,
stay writable while its type is the base `RealmConfig`.

No retry, and no other command or tool on this profile, gets past the
refusal. Don't switch or add a profile to get round it, and never ask for a
password: which sign-in to use is the user's call. Instead:

1. Write the change out in full for the user in your reply, not as a file in
   the workspace: the policy card's JSON, or the `realm.json` attributes that
   change.
2. Ask them to make it in the Boxel app, where their own sign-in writes it:
   in code mode, or by asking the AI assistant there.
3. Leave those files unchanged in the local workspace. If you already changed
   them, put them back: delete a policy card you added, and return
   `realm.json` to the realm's copy (`boxel file read realm.json --realm
   <url>`). Otherwise every later push carries them, and the realm refuses
   every card and module in it along with them (images and other binary
   files still go).
4. Carry on with the rest of the work, and check the policy (§9, §10) once
   they say it's saved.

## 2. The card shape

The definitions live in the catalog realm:

```
RealmPolicy   (CardDef)   rules     = containsMany(PolicyRule)
PolicyRule    (FieldDef)  targetType = contains(CodeRefField)
                          paths     = contains(PathSpecifierField)
                          grants    = containsMany(OperationGrant)
OperationGrant(FieldDef)  operation              = contains(StringField)
                          paths                  = contains(PathSpecifierField)
                          where                  = contains(PolicyPredicateField)
                          actingUser             = contains(StringField)
                          blocklist              = contains(StringField)
                          rateLimitRequests      = contains(StringField)
                          rateLimitWindowSeconds = contains(StringField)
```

An instance adopts from `@cardstack/catalog/realm-policy/realm-policy`, name
`RealmPolicy`. Write it as JSON. A rule is a field holding a `containsMany` of
grants, and the card API renders no editor for a `containsMany` nested inside a
field, so the card's edit view can't reach a rule's grants.

**`targetType`** is a code ref, `{ "module", "name" }`. The module is an
absolute URL, a prefix form (`@cardstack/base/card-api`), or a path relative to
the policy card's own URL — `../classroom` for a policy card at
`policies/education` in the realm that holds `classroom.gts`. A module that
re-exports the type works too.

**`operation`** is the name a caller invokes — a base operation (`read`,
`update`, `query`, …) or a named operation the type declares (`rename`).

**`where`** takes three forms:

| `where`                                   | Means                                                                 |
| ----------------------------------------- | --------------------------------------------------------------------- |
| absent or `null`                          | Unconditional — the grant admits every card the rule matches           |
| `".teacherIds \| any(. == actor())"`      | A BXL predicate over the card's stored values                         |
| `{ "bxl": ".headTeacher == actor()", "snapshot": true }` | A predicate that may read computed values and searchable links (§8) |

`""` (or whitespace) is not "no condition"; it records `invalid-predicate`.
Leave `where` out for an unconditional grant.

**`paths`**, on a rule or a grant, is a list of path prefixes relative to the
root of the realm the policy governs: `["blog/", "posts/"]`. It limits the
rule's or the grant's reach to the cards and files stored under those paths
(§3, [Paths](#paths)). Absent, `null` or `[]` means no path limit.

| Prefix          | Names                                                      |
| --------------- | ---------------------------------------------------------- |
| `blog/`         | The `blog` directory and everything under it, at any depth |
| `blog/intro.json` | That one file (a card is stored as `<path>.json`)        |
| `/`             | The whole realm, the same as no limit                      |

- **A prefix is literal and matched whole segment by segment.** `blog/` never
  matches `blog-old/` or `blog.json`, and matching is case-sensitive. A
  leading `/` is optional. There is no wildcard: `*` and `:` as written are
  refused, so that a pattern form can be added later. Write `%2A` or `%3A` to
  name a file whose name holds one.
- **It is matched against the path as the realm resolves it**, with its
  percent-escapes decoded once, so `%2E%2E` can't climb out and `Blog/` isn't
  `blog/`.
- **A prefix is refused** when it is empty, starts or ends with whitespace, or
  holds an empty segment, a `.` or `..` segment, a backslash (as written or
  encoded), `?`, `#`, a control character or a malformed escape. One bad
  prefix takes out the whole rule or grant with `invalid-paths` (§9), never
  only that prefix: the list left over could be empty, which means everywhere.
- **It can't read the caller or the realm's settings.** `users/{actor()}/` is
  not a path. Scope by caller in `where`.

A stored `paths` that isn't a list of strings makes the card fail to load
(`policy-card-unloadable`), as a malformed `where` does. In the card's editor
the field shows a warning on a bad prefix, and says when an empty list means
the whole realm.

**`actingUser`**, **`blocklist`**, **`rateLimitRequests`** and
**`rateLimitWindowSeconds`** are BXL expressions, each a string, that say how a
grant treats callers who aren't signed in: the user such a caller's write is
made as, the addresses the grant refuses, and how many requests one address
may make through it (§12). A grant admits such a caller only when its `where`
names them (`actor() == "anonymous"`). Leave all four out for a grant that
admits signed-in callers only.

**Any other shape breaks the whole card, not just the grant.** An object with a
key besides `bxl` and `snapshot`, a `bxl` that isn't a string, or a `snapshot`
that isn't a boolean (`"yes"`) fails the card when it is indexed. The realm then
records `policy-card-unloadable` and the whole policy is out of force: every
signed-in caller the realm's permissions decline gets 500, and every caller who
isn't signed in gets 401 `actor-required` (§9).

The card also carries operations no grant can reach: `validate`, on the
`validate` base, which answers what the policy compiles to (§9), and `explain`,
on the `explain` base, with its draft, search and listing forms, which answer
what it decides for one caller, card and operation (§10). Its isolated view
runs both.

## 3. What a grant admits

**A policy only widens access.** A request the realm's permissions allow never
reaches the policy — a realm writer's write and a realm reader's read evaluate
no predicate. The policy is consulted only for what the permissions declined:
everything, for a caller with no permission on the realm; writes, for a caller
who may read it. A caller who isn't signed in reaches it only through a grant
that opts in (§12). The two exceptions are the policy's own tools: an `explain`
runs the predicates for the actor it names, and a `validate` compiles the
policy (§9, §10). A route that needs a realm administrator, such as
`_permissions`, answers on the permissions alone, and no grant reaches it.

**Taking a realm permission away doesn't revoke a caller a grant admits.** It
sends their next request to the policy, which may admit it. To take access
away at once, change what the grant's predicate reads on the card (take their
id off `teacherIds`), or change the policy. The direct lane sees a card edit on
the next request, and a search sees it once the card is reindexed (§7). Both
lanes see a policy-card edit once the policy card is reindexed (§9).

**Grants union.** A request is admitted when any grant in any rule that
matches holds. Order changes nothing, and nothing in a policy denies. Two rules
on the same type are two sets of grants, either of which can admit.

**A rule covers its type and every subtype, never an ancestor.** A rule on
`Classroom` covers a `Homeroom extends Classroom`; a rule on `Homeroom` does not
cover a plain `Classroom`.

**Name the root type to mean everything:**

| You mean            | `targetType`                                                       |
| ------------------- | ------------------------------------------------------------------ |
| every card          | `{ "module": "@cardstack/base/card-api", "name": "CardDef" }`        |
| every file          | `{ "module": "@cardstack/base/file-api", "name": "FileDef" }`        |

**Never `BaseDef`.** A rule on `BaseDef`, or on any field definition, compiles
to no grants: the realm records each grant on it as `unknown-operation` ("BaseDef
has no `read` operation…"), whatever operation it names. The message blames the
operation; the cause is the type.

**A named operation is grantable only on the type that declares it, or a
subtype.** A rule on `CardDef` naming `rename` records `unknown-operation` even
though `Classroom` declares `rename`, and that grant is inactive. Put the grant
on a rule for `Classroom`.

**A grant on a named operation never grants its base.** Granting `rename` (a
`transform`) does not grant `transform`; granting `appendActivity` (a `create`)
does not grant a plain `create` of the card type it mints. That is the point of
a named operation: the grant admits the one narrow write the declaration
expresses.

**What each target carries.** A card carries `read`, `readSource`, `create`,
`update`, `delete`, `query`, `transform` and `appendContainsMany`, plus its
named operations. On a **file**, a grant only ever admits `readSource` (§5).
`explain` and `validate` are never granted (§11).

**A `query` grant only scopes search.** It never admits a direct read of a
card, and a `read` grant never puts a card in anyone's search results. To let a
teacher both open and list their classrooms, grant both (§7).

**A granted `update`, `delete` or `create` admits the card+json `PATCH`,
`DELETE` and `POST`**, and each runs the operation the card's type declares
under that name, as `_operations` does: a type's soft `delete` withdraws the
card whichever route removes it (`card-operations-authoring` §2). A card+json
write that side-loads cards in `included` is refused to a caller the
permissions declined, whatever the grants say. **A granted card+json
write answers with the whole card.** A `POST` or `PATCH` answers with the
card's indexed document without running the type's `read`, so no `output` a
`read` declares narrows it, and a `PATCH` that changes nothing still answers
with it. Grant a card+json write only where the caller may see the whole card.

**A granted `read` serves the card's whole representation**, as the type's own
`read` declaration shapes it for every caller: under the default `links:
'full'`, the linked cards and the results of query-backed fields arrive in
`included`, even when the caller holds no grant on those cards' types and a
direct read of one would be refused. Under `links: 'ids'` the relationships name
their targets and nothing is assembled. The realm records
`grant-reaches-ungranted-type` against such a grant as a warning (§9). **A
declaration applies uniformly**: the response shape never depends on how the
caller was authorized, so a grant can't be given a narrower representation than
a realm reader gets — narrow the declaration itself (`card-operations-authoring`
§2).

### Paths

A rule's and a grant's `paths` narrow what the type already scopes. They never
replace the type: every rule still names a `targetType`, and a rule on
`CardDef` limited to `blog/` covers every card under `blog/` and no file.

```json
{
  "targetType": { "module": "../blog-post", "name": "BlogPost" },
  "paths": ["blog/"],
  "grants": [
    { "operation": "read" },
    { "operation": "update", "paths": ["blog/drafts/"],
      "where": ".authorIds | any(. == actor())" }
  ]
}
```

Here anyone the realm's permissions decline may read every `BlogPost` under
`blog/`, and an author may update their own posts under `blog/drafts/`.

- **A grant admits a target only under both its rule's paths and its own.**
  A target needs a type the rule covers, a path that matches the rule's
  `paths` and the grant's, the operation the grant names, and a `where` that
  holds. A grant can narrow its rule but never reach past it. A grant whose
  paths share no path with its rule's admits nothing and records
  `grant-paths-outside-rule` (§9).
- **A card is matched by the path of its stored file** (`blog/intro.json`), a
  file by its own path. A card+json URL with no `.json` matches the same way.
- **Paths are matched first.** The gate matches a target's path against the
  grants that name the operation before it evaluates any `where`, so a target
  outside every such grant's paths is refused without one. A refusal there
  answers as any other does (§13).
- **A path never reaches what no grant may.** Whatever `paths` names, `/`
  included, no grant reaches the realm's config card, a policy card (§11) or a
  path the realm ignores.
- **A path is not a boundary for linked cards.** A granted `read` serves the
  card's whole representation, links included (above), and the linked cards
  can be stored anywhere. So a path-limited `read` or `query` grant doesn't
  make its type readable for the reach warnings (§9).
- **Paths or `where`?** Use `paths` for where cards are stored, which is
  literal and the same for every caller. Use `where` for who the caller is or
  what the card holds. Don't write `startswith` on `.id`: the id is the card's
  absolute URL, so the test breaks when the realm moves, and it can't judge a
  create or a search.

## 4. The create lane

A create has no stored card to test, so it is matched and judged differently.

- **It is judged by the resolved type**, never by the type the payload claims.
  A payload whose `adoptsFrom` names a module that re-exports `Bulletin` is a
  `Bulletin` create; one whose class is *called* `Bulletin` but resolves to
  `Classroom` is a `Classroom` create.
- **A `CardDef` rule granting `create` covers every create.** A rule on a type
  covers creates of its subtypes.
- **Only a `create` grant admits a create.** `read`, `update` and `delete` grants
  never do, on any type.
- **A `where` on a create reads the card being minted** — its attributes as the
  payload leaves them after staging. A named create anchored on an existing
  card (`appendActivity` invoked on a classroom) is judged by that card instead.
- **A create grant cannot use a snapshot read.** The new card is not in the
  index yet; a `create` grant with a `snapshot` predicate that reads a computed
  or linked value records `unsnapshotted-policy-read` (§8).
- **`adoptsFrom` must name an absolute or prefix-form module.** A create whose
  type is `{ "module": "./bulletin" }` is refused with 400 `invalid-params`
  through `_operations` for every caller, realm owner included, and through a
  card+json `POST` for every caller the realm's permissions decline: a card
  that isn't stored yet has no location for a relative module to resolve
  against.
- **For a caller who cannot read the realm, the realm chooses the new card's
  id.** It lands under the type's directory (`…/Bulletin/<minted>`). A `lid`
  still links the cards of one batch to each other, but names no file. Their
  card+json `POST` targets the realm root; a `POST` to a subdirectory answers
  404, or 401 `actor-required` to a caller who isn't signed in (§12).

### Where a create's card lands, and the paths it is judged at

**A create is judged at the path its card will be stored at**, and a rule's
and grant's `paths` must both cover that path. The realm works the path out
before it judges, the same way the write will:

| The create                                                        | The card is stored at                                         |
| ----------------------------------------------------------------- | ------------------------------------------------------------- |
| Names a creation path (`"boxel:creationPath": "blog/my-first-post"`) | `blog/my-first-post.json`, with no type directory             |
| By a caller who can't read the realm, naming none                  | `<declared directory>/<Type>/<id the realm picks>.json`       |
| By a reader who names a directory                                  | `<their directory>/<Type>/<id>.json`                          |
| Otherwise                                                          | `<declared directory, or the root>/<Type>/<id>.json`          |

The type directory is the one the realm names after the resolved type, and can
span more than one segment. So a grant limited to `blog/` admits a plain create
only where the card lands under `blog/`: by a reader who creates in `blog/`, or
under a declared directory inside it. A grant never admits creating a file.

**A declared directory** comes from the type's `create` declaration
(`card-operations-authoring` §2): a realm setting, read from `realm.json`'s
`config`, and a default for where the realm doesn't set it.

```ts
@operation static submit = {
  base: 'create',
  of: () => Submission,
  directory: { setting: 'submissionDirectory', default: 'submissions/' },
};
```

- **Write the grant's paths against the directory the realm resolves.** A path
  is literal, so it can't follow the setting. When a grant on such a create,
  with its rule's paths, doesn't cover the resolved directory, the compile
  records `grant-misses-declared-directory` (§9) and keeps the grant: callers
  who can't read the realm can never create through it, though readers who
  choose a directory inside its paths still can. Changing the setting compiles
  the policy again, so the warning follows the setting. The message says whose
  paths miss, the grant's, the rule's or both, and so which to change.
- **A create that names no `of`** lands its card under whatever type the
  caller's document adopts, so its grant misses only where its paths share no
  path with the declared directory.
- **Only the policy card a realm's pointer names is judged against that
  realm's settings**, however the pointer spells the card (by id or with
  `.json`). A `validate` of a policy card compiles it in the realm that holds
  the card, so a card governing another realm records no such warning there;
  ask the governed realm's config card (`validatePolicy`) instead.
- **A setting that isn't a directory refuses the create**, as does one naming
  a directory where the realm ignores the card's file. A reader gets 400
  naming the setting, and the create never falls back to the default. A
  caller who can't read the realm is told only what the gate says: 404 as if
  nothing were there, unless a grant with no path limit admits them.
- **A caller who can't read the realm never chooses the directory**, and can
  name a creation path only when the declaration sets `allowCreationPath:
  true`; otherwise it answers 403. A creation path at a taken path answers
  409, so opting in lets such a caller learn whether a path inside the grant's
  paths is taken. The warning isn't recorded for a create that allows creation
  paths.
- **A create grant whose paths miss where such a caller's card lands**, such
  as one on `blog/` for a create that declares no directory, admits only
  callers who can read the realm. The compile reports that only against a
  declared directory, because a grant for editors of one section is often
  written that way on purpose.
