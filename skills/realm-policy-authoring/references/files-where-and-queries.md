# Realm Policy: Files, `where` Predicates, Queries & Snapshots

## 5. Files and source

`readSource` is the read of a path's stored bytes: a data file's bytes, a
module's source, or a card's raw `.json`. It is the one operation a grant
admits on a file, and it is judged differently from every other read, because
it is matched on what is stored at the path rather than on an index row.

### How a file resolves to a type

A card's `.json` is matched on the card's type. Every other stored file is
matched on the `FileDef` subclass its **extension** names, and nothing else:
not its bytes, not its index row. **Renaming a file changes which rule matches
it, and whoever can write a file chooses its name.** A realm writer who saves
a document as `notes.png` puts it under every grant on `PngDef` and `ImageDef`.

A rule matches through ancestry (§3), so a rule on an intermediate class
covers every extension beneath it:

| Name                                        | Resolves to                                  | Also matched by a rule on        |
| ------------------------------------------- | -------------------------------------------- | -------------------------------- |
| `logo.png`                                  | `PngDef`                                     | `RasterImageDef`, `ImageDef`, `FileDef` |
| `photo.jpg`, `photo.jpeg`                   | `JpgDef`                                     | `RasterImageDef`, `ImageDef`, `FileDef` |
| `icon.svg`                                  | `SvgDef`                                     | `ImageDef`, `FileDef` — not `RasterImageDef` |
| `notes.md`, `notes.markdown`                | `MarkdownDef`                                | `FileDef`                        |
| `readme.txt`                                | `TextFileDef`                                | `FileDef`                        |
| `build.log`                                 | `LogFile`                                    | `TextFileDef`, `FileDef`         |
| `grades.csv`                                | `CsvFileDef`                                 | `FileDef`                        |
| `syllabus.pdf`                              | `PdfDef`                                     | `FileDef`                        |
| `song.mp3`                                  | `Mp3Def`                                     | `AudioDef`, `FileDef`            |
| `song.mid`                                  | `MidiDef`                                    | `FileDef` — not `AudioDef`       |
| `clip.mp4`                                  | `Mp4Def`                                     | `VideoDef`, `FileDef`            |
| `data.json` whose bytes are not a card document | `JsonFileDef`                            | `FileDef`                        |
| `Classroom/1.json` holding a card document  | The card's type, from its `adoptsFrom`       | That type's ancestors, up to `CardDef` |
| `theme.css`, `site.yml`, `LICENSE`, `.gitignore`, `bundle.mjs` | `FileDef` itself          | —                                |
| `util.ts`, `app.js`                         | `TsFileDef`: module source (see below)       | Nothing else — not `FileDef`     |
| `classroom.gts`, `app.gjs`                  | `GtsFileDef`: module source (see below)      | `TsFileDef` — not `FileDef`      |

- **The extension is the last dot of the file name, in any case.** `photo.PNG`
  is a `PngDef`; `backup.tar.gz` is a `.gz`, which no def covers, so `FileDef`.
- **An extension no def is written for, or none, resolves to `FileDef`
  itself.** So does a dot-file: `.gitignore` has no extension. A rule on a
  narrower type never matches one.
- **A `.json` is a card's source only if its bytes are a card document.** It is
  then matched on the type the document names, judged from the stored bytes,
  never from the index, so a card written a moment ago and not yet
  indexed is matched on its new type. A card whose type doesn't resolve is
  matched by nothing, not read as a data file. Any other `.json` is a
  `JsonFileDef`.
- **A path with nothing stored at it is matched by nothing**, so a grant
  answers "not found" for it as for a file it refuses.

Name a narrower type in `targetType` the way §2 names any type —
`{ "module": "@cardstack/base/image-file-def", "name": "ImageDef" }`.

### What a `readSource` grant serves

- **A grant on a card type serves that card's raw `.json`**, and a subtype's. A
  rule on `CardDef` granting `readSource` serves every card's raw source except
  the realm's config card and policy cards, which no grant reaches (§11).
- **A card's `.json` is its whole stored document**, including every field the
  type's `read` declaration leaves out of a read. A `readSource` grant beside a
  narrower `read` hands the caller everything that `read` was written to
  withhold. Grant `readSource` on a card type only where the caller may see all
  of it. It is not a superset of a read either: a default `read` carries the
  linked cards in `included`, and the stored document holds only their ids.
- **A rule on `FileDef` serves every stored file that isn't module source**:
  every data file, every dot-file (`.gitignore` and the like), and files of
  types nobody has written a def for. A rule on `FileDef` is a catch-all; to
  keep dot-files out, grant a narrower type (`ImageDef`, `PdfDef`, …), which a
  dot-file never matches.
- **No grant reaches a path the realm ignores**: anything in a `.git` or
  `node_modules` directory at any depth, and whatever the `.gitignore` at the
  realm's root names. A caller reaching the realm only through grants is told such a path
  holds nothing. The `.gitignore` itself is served by a rule on `FileDef`
  unless its own patterns name it.

### Over HTTP

A `readSource` grant is honored on the routes that serve a path's bytes: the
`card+source` read, the realm's raw file serve, and the module serve a
browser's `import` reaches, `GET` and `HEAD`. For a caller the realm's
permissions decline:

- **The `card+source` read takes the name exactly as given: no extension
  fallback and no redirect.** Ask for `Classroom/1.json`, not `Classroom/1`;
  `room.v2` is not redirected to `room.v2.json`, and `classroom` is not
  `classroom.gts`.
- **The module serve resolves an import name as it does for a reader.**
  `./classroom` reaches `classroom.gts`, and the gate judges the module the
  name resolved to, so a grant on `GtsFileDef` serves it by either name.
- **The gate decides before any cache answers**, so a refused caller's answer
  never depends on what a reader's requests cached. A caller it admits to a
  module is served from the module caches a reader is, and a module compiled
  for them fills those caches for whoever asks next. Source they read on
  `card+source` or the raw file serve isn't cached.
- **A granted response is always `Cache-Control: private`.**
- **`If-None-Match` and the other validators count only after the gate has
  admitted the read**, so a refused caller can't probe a file's content with an
  `ETag`.
- **A refused `GET` is a 404 identical to a missing path**, and a refused
  `HEAD` gets the realm's discovery answer, as for any path such a caller can't
  read (§13).

### Predicates on a file

A file has no document to read. A `where` on a file rule sees the file's URL,
through `instance("id")`, the caller, through `actor()`, and the realm's
settings, through `realmConfig()`. `.` holds no fields and `instance()` no
other key, so write the predicate on those:

```json
{
  "operation": "readSource",
  "where": "instance(\"id\") | startswith(\"https://school.example/education/handouts/\")"
}
```

The path is a name a writer chose, so a path predicate inherits the rename
caveat above: anyone who can write into `handouts/` decides what it serves.

### Code is a file a grant can name

Module source is matched like any other file, on the type its extension names,
but only on the part of that type's chain that is code:

- **A rule on `TsFileDef` covers every module**: `.ts`, `.gts`, `.js` and
  `.gjs`. A rule on `GtsFileDef` covers the ones with templates, `.gts` and
  `.gjs`. `GtsFileDef` extends `TsFileDef`, so a `.gts` is matched by either.
  Other script extensions (`.mjs`, `.cjs`) are not module source to the realm:
  they are data files a `FileDef` rule serves.
- **A rule on `FileDef` does not reach code.** A module's chain stops short of
  `FileDef`, so the catch-all written for a realm's data files never serves
  the modules that render them. Only a rule naming a code type does.
- **A `readSource` grant on a code type serves the modules it covers** to the
  callers its `where` admits: their source on `card+source`, and the
  transpiled module a browser imports, by path or by import name (see
  [Over HTTP](#over-http)).
- **Its `where` reads what a data file's does**: `actor()`, `instance("id")`
  and `realmConfig()` (see [Predicates on a file](#predicates-on-a-file)).
- **A granted module is served `Cache-Control: private`**, from the same
  module caches a caller with the realm's own read is served from, once the
  gate has admitted the read (see [Over HTTP](#over-http)), so serving it to a
  granted caller costs no more than serving it to a reader. A shared cache in
  front of the realm (a CDN or a proxy) never stores a granted module, because
  it would answer without the gate: past each grant's blocklist and rate
  limit, and after a grant is narrowed or removed. Put modules that need to be
  CDN-cacheable in a realm with a `*: read` permission.
- **A code grant can open modules to callers who aren't signed in**, as any
  file grant can, when its `where` names them (§12). A card opened to visitors
  needs its module opened to them too, or the card reads and fails to render.
  Each module served to a visitor, a 304 included, counts against the grant's
  rate limit, and a browser imports several modules for one card.
- **A module no grant reaches is refused as any file is:** a signed-in caller's
  `GET` gets a 404 identical to a missing path, a `HEAD` gets the realm's
  discovery answer, and a caller who isn't signed in gets 401
  `actor-required` (§12, §13).

So **code and data can live in one realm.** A caller who reaches the realm only
through grants needs the module behind every card they are granted, or the card
reads and fails to render. Grant the code to the same people as the cards. A
project realm lets the reviewers its `realm.json` lists read and find its
plans, and load the code that renders them:

```json
{
  "rules": [
    {
      "targetType": { "module": "../plans/project-plan", "name": "ProjectPlan" },
      "grants": [
        { "operation": "read",  "where": "realmConfig(\"reviewers\") | any(. == actor())" },
        { "operation": "query", "where": "realmConfig(\"reviewers\") | any(. == actor())" }
      ]
    },
    {
      "targetType": { "module": "@cardstack/base/ts-file-def", "name": "TsFileDef" },
      "grants": [
        { "operation": "readSource", "where": "realmConfig(\"reviewers\") | any(. == actor())" }
      ]
    }
  ]
}
```

All three grants read one list, the realm's `config`
(`"reviewers": ["@reviewer:example.org", …]`), so adding or removing a
reviewer is one edit to `realm.json`. The `query` grant's `where` reads nothing
of the card, so a search settles it once for its caller (§7). To let different
people see different plans, keep the list on each plan instead
(`.reviewerIds | any(. == actor())`), which compiles to a filter, and keep the
code grant's list a superset of every plan's.

**`validate` warns when the code grant is missing.** A `read` or `query` grant
on a type the realm defines, in a policy with no `readSource` grant on
`TsFileDef` or `GtsFileDef`, records `module-not-granted` (§9). A rule on
`CardDef` counts too, by the realm's own types it holds cards of. A code grant
covers only the kinds of caller it can admit: one whose `where` is
`actor() == "anonymous"` serves visitors, not the signed-in callers a read
grant names. Beyond that, the check never evaluates the code grant's `where`,
so a reviewer listed on a plan but missing from the code grant's list reads the
plan and can't render it, with no warning, and a code grant narrowed by path
(below) silences the warning even for cards whose module lies outside it. Nor
can it tell a module's extension, so a grant on `GtsFileDef` alone silences the
warning while cards whose type is defined in, or descends from, a `.ts` module
still fail to render. Grant the code on `TsFileDef`. A grant never implies
another, so the read grant can't carry the code with it.

A rule on `TsFileDef` serves every module in the realm, including ones no
granted card uses. To serve fewer, narrow the predicate by path
(`instance("id") | startswith(…)`), as for any file. Module source is
readable code, so grant it only where the caller may read all of what it
covers.

Keeping the definitions in a separate realm everyone can read, as the school
example does with `school-code` (§10), is another arrangement, not a
requirement.

### What needs the realm's own read

A grant reaches files, never the realm's file tree or the routes that analyze
its code:

- **The directory listing.** A caller who reaches the realm only through grants
  is told a directory holds nothing.
- **Code mode's routes**: `_dependencies`, `_card-dependencies` and `_lint`.
- **A shimmed module**, which the host serves from its own bundle rather than
  from the realm's files.

So **code mode needs the realm's own read permission** — browsing the file tree
does, whatever the grants say about the files in it. The host doesn't offer
code mode to a caller without it: the submode switcher, a card's error and an
attached file offer no way in, and the assistant's tools that open code mode
refuse. That is a courtesy, not the boundary; the endpoints are. A shared link
can still land a grant-reached caller in code mode, where the file tree is
refused and only a file a grant reaches opens — and a card's `.json` granted
by `readSource` can show there beside a preview its missing `read` refuses.
Anyone who authors code in a realm needs the realm's own read permission, and
its write permission to save.

## 6. Writing `where`

A predicate is BXL validated against the **`policy` profile**. It must evaluate
to exactly `true`; anything else — `false`, `null`, a string — does not hold.
`bxl-authoring` covers the language; this section covers what the profile
changes.

### What `.` is

`.` is the card's **stored** values, projected the way a card operation sees
them:

| Read                                   | Gets                                                             |
| -------------------------------------- | ---------------------------------------------------------------- |
| `.title`, `.address.city`              | Stored scalars and contained values                               |
| `.id`                                  | The card's own URL                                                |
| `.lead.id`                             | The absolute URL a `linksTo` names (relative links are resolved)  |
| `.lead == null`                        | An unset `linksTo`                                                |
| `.teachers \| any(.id == "https://…")` | A `linksToMany`, as a list of `{ id }`                            |

There is no `.attributes` or `.relationships`. A computed field's value and a
linked card's fields are **not** in `.` — reading one needs `snapshot: true`
(§8).

### The calls

| Call                 | Gives                                                                         |
| -------------------- | ----------------------------------------------------------------------------- |
| `actor()`            | The caller's Matrix user id, `"@teacher:school.example"` — only that. For a caller who isn't signed in, `"anonymous"`, which only a grant whose `where` names it admits (§12) |
| `instance("key")`    | One of the card's raw stored attributes; `instance("id")` is its URL          |
| `realmConfig("key")` | A setting from the governed realm's `config` object on `realm.json`            |
| `policy("field")`    | A stored field of the policy card itself. `RealmPolicy` declares only `rules` beside what every card carries, so a value of your own needs a `RealmPolicy` subtype that declares the field (§12) |

`params()` is refused (`invalid-predicate`): a grant decides whether a caller
may invoke, never what they sent. `NOW()`, `TODAY()` and the random functions
are refused too — a predicate gives one answer for one card and one caller.

```json
{ "operation": "approve", "where": "realmConfig(\"approver\") == actor()" }
```

with the governed realm's `realm.json` holding
`"config": { "approver": "@principal:school.example" }`.

### Membership: `any(. == actor())`

Spell "the caller is in this list" as:

```
.teacherIds | any(. == actor())
```

- `actor() in .teacherIds` compiles and **throws** on every card.
- `contains` is a **substring** match: `.teacherIds | contains([actor()])` holds
  for `@bob:school.example` against a list holding `@bob:school.example.org`. The
  realm refuses it — see below.

### Partial-match builtins are refused

Any call that can hold for a value it matches only in part records
`partial-match`, and the grant is inactive. The call is refused wherever it
appears in the predicate, not only next to `actor()`:

| Kind                         | Refused                                                                       |
| ---------------------------- | ----------------------------------------------------------------------------- |
| Substring                    | `contains`, `inside`, `index`, `rindex`, `indices`, `FIND`, `SEARCH`, `isIn`  |
| Pattern                      | `test`, `match`, `capture`, `scan`, `matches`, `like`                          |
| Nearest-value lookup         | `MATCH`, `LOOKUP`, `LOOKUP_BY`, `VLOOKUP`, `VLOOKUP_BY`, `HLOOKUP`, `XLOOKUP`, `bsearch` |
| Internal helpers             | any call whose name starts with `_`                                            |
| Anchored at a variable value | `startswith`, `endswith`, `ltrimstr`, `rtrimstr`, `trimstr` — unless their one argument is a fixed string literal |

Compare strings with `==`. A fixed prefix or suffix is allowed, and the realm
cannot check where the literal ends, so end a prefix at a delimiter and start a
suffix at one:

```
actor() | endswith(":school.example")
```

`":school.example"` cannot be satisfied by `@eve:evilschool.example`;
`"school.example"` can.

### Parenthesize every membership test in a compound predicate

`|` binds more loosely than `or` and `and`, so an unwrapped second test joins
the first pipeline and the predicate throws:

```
(.teacherIds | any(. == actor())) or (.leadTeacherIds | any(. == actor()))
```

### Other refusals

All of these record `invalid-predicate`, whose message names the rule broken:

- **Single quotes.** `.status == 'open'` doesn't tokenize. Use double quotes —
  escaped inside JSON: `".status == \"open\""`.
- **Aggregates** — `SUM`, `COUNT`, `MAX`, jq `max`/`min`, and the rest.
- **Error masking** — `try`, `IFERROR`, `ISERROR` and kin. A predicate that
  fails must fail visibly.
- **Structure** — `def`, `reduce`/`foreach`, `..`, assignment, `label`/`break`,
  `@base64` and the other formats.

Bindings (`. as $c`), `IF(…)`, `has(…)`, `length`, `tonumber`, case folding and
`split` are fine.

### A predicate that throws

A predicate that throws on a card — `(.title | tonumber) > 0` on a title that
isn't a number — **denies**, unless another grant holds. When none does, the
caller gets 500 `policy-predicate-failed` if they may read the realm, and the
same 404 as any refusal if not; explaining the decision answers
`predicate-threw` (§10). A throw
is a bug in the policy, not a refusal: guard the value (`.title != null and
…`) rather than relying on it.

## 7. `query` grants and search

A `query` grant is never evaluated card by card. Its predicate is compiled into
a search filter, and every ad-hoc search by a caller the realm's permissions
decline — the realm's `_search` and `_federated-search` — is narrowed by it.

**A grant on a named query is a different grant.** A grant whose `operation`
names a `query` operation the type declares (`listMySchedules`) compiles its
`where` the same way, and its filter narrows only that saved search, invoked by
name. It never admits an ad-hoc search, and a grant on `query` never admits the
saved one: granting a saved search is not granting the freedom to write any
filter over its type. Prefer the named form when the type's `query`
declaration narrows what each row carries (its `links`), since an ad-hoc search
serves every row with its whole link closure. A predicate the filter compiler can't express records
`policy-not-filterable`, and the grant admits nothing.

What compiles:

| Predicate reads                       | Compiles when                                                          |
| ------------------------------------- | ---------------------------------------------------------------------- |
| A text field                          | `==` / `!=` against a string or `actor()`, on a field whose type is exactly `StringField`, `TextAreaField`, `MarkdownField` or `ReadOnlyField` |
| A number field                        | `==`, `!=`, `<`, `<=`, `>`, `>=` against a number literal, on exactly `NumberField` |
| A `containsMany` of text              | Membership only: `.teacherIds \| any(. == actor())`                     |
| A `linksTo`                           | `.lead.id == "<absolute URL>"`                                           |
| A `linksToMany`                       | `.teachers \| any(.id == "<absolute URL>")`                              |
| A computed field                      | Only with `snapshot: true`, under the same rules as a stored field      |
| No condition                          | Always — every card of the type and its subtypes                        |
| Nothing of the card                   | Settled once per search: every card or none (below)                     |

Combine with `and`, `or` and `not` — except that a membership test or an id
comparison can't sit under `not` or `!=`.

**A `query` grant's `paths` narrow the search too.** The grant's paths and its
rule's are ANDed into the filter the grant compiles, as a prefix test on where
each card is stored, so a search lists only the cards under them. The path
condition travels with the grant's other filters, so explaining the search
shows it (§10). A grant with no `where` but with `paths` lists every card of
its type under those paths.

**A predicate that reads nothing of the card is settled once per search.** One
that reads only `actor()`, `realmConfig()`, `policy()` and fixed values, such as
`realmConfig("reviewers") | any(. == actor())`, has the same value for every
card. A search runs it once for its caller, before anything is composed: where
it holds, the grant admits every card of its type and subtypes, as a grant with
no condition does; where it doesn't hold, or throws, the grant adds nothing. No
row is judged. A change to `realm.json` reaches the next search once the realm
has indexed it. Any read of the card at all takes the predicate down the
filter path instead. So does any variable binding (`realmConfig("x") as $list |
…`), whatever it binds, and any builtin called at the top of the predicate,
where its input is the card (`IN(…)`, `IF(…)`): start from the setting and pipe
it on, as `realmConfig("reviewers") | any(. == actor())` does. So a predicate
that mixes the two,
`(realmConfig("reviewers") | any(. == actor())) and .status == "open"`, records
`policy-not-filterable`. To scope by both, either list the reviewers on each
card (`(.reviewerIds | any(. == actor())) and .status == "open"` compiles), or
grant the listed reviewers a named query whose own filter does the narrowing:
`listOpenPlans`, declared with `eq: { status: 'open' }`, granted with
`realmConfig("reviewers") | any(. == actor())`.

What doesn't compile, and records `policy-not-filterable`:

- `realmConfig()` or `policy()` beside a read of the card, and string functions
  — `startswith`, `ascii_downcase`, even where the gate would accept them.
- A link's id compared with `actor()`, a relative URL, or a prefix-form id. A
  link is a card, never a person; compare `actor()` with a text field that holds
  user ids.
- A link compared as a whole, `.lead == null` included — only its `.id` is
  comparable. The gate accepts `.lead == null`; a search filter doesn't.
- Any field of a linked card (`.lead.name`), even with `snapshot: true`.
- A query-backed field, in any form.
- Bindings (`. as $c`) and variables, though the gate accepts them.
- `true`/`false` literals, fields of any other type (`BooleanField`, `DateField`,
  custom fields), a whole list (`.teacherIds == […]`), a list position
  (`.teacherIds[0]`), lists of numbers, arithmetic, `//`, `if`, and one field
  compared with another.

How a filter and its predicate can differ:

- **The filter can be narrower.** A comparison BXL holds for an unset value
  doesn't list a card that has none: `.roomNumber < 200` holds in BXL for a
  classroom with no room number (`null < 200`), and `.providerId != actor()`
  for one with no provider, and the filter lists neither. Say `== null` when
  you mean those cards — `.providerId == null` compiles.
- **A subtype that redeclares a field the filter compares is kept out of that
  comparison**, so its cards aren't judged by a field that means something else
  there. A subtype in the governed realm that declares the compared field as a
  computed field, a query-backed one, another type, or a list, or doesn't
  declare it, never comes back from a search through a grant resting on that
  comparison alone, though a direct read, which runs the predicate against the
  card itself, may still admit it. Under `snapshot: true` a computed
  redeclaration reads alike and is judged as usual, and a link compared by its
  `.id` reads the same whatever it links to. A subtype that declares the field
  back as the rule's type does is judged as usual. No issue is recorded; an
  explain of the search shows the exclusion in `search.fragment`, as a `not`
  of the subtype beside the comparison (§10). If the realm can't name such a
  subtype in a filter, the grant records `policy-not-filterable`.
- **A caller's filter and a grant that test the same path into a list must
  be satisfied by one element of it.** The search runs the caller's filter and
  the grants as one query, so where both test the list itself, or the same
  field of the cards it links to, one element has to meet both conditions.
  With the grant `.teacherIds | any(. == actor())`, a teacher who searches
  `teacherIds` for themselves finds every classroom they teach, and a search of
  `teacherIds` for a colleague finds none of those classrooms, not even one
  that lists them both. A classroom another of their `query` grants admits,
  such as one they own, is still found. Write such a search against another
  field. Conditions on
  different fields of a list's items are each met by any element, not
  necessarily the same one. A saved search's own filter is composed the same
  way. The limit only ever removes rows, never adds one.

A `query` grant compiles only on a card type, so a caller a grant reaches never
searches file rows. The config card and every policy card are left out of
every policy-scoped search, so even an unconditional `query` grant on `CardDef`
does not list them.

## 8. `snapshot: true`

A predicate reads the card's stored source by default. Stored source holds a
link as a reference and holds no computed value at all, so a grant that needs
either opts into a **snapshot**: the realm lays the card's indexed values under
its stored ones before evaluating.

| Predicate reads                                         | Needs                                              |
| ------------------------------------------------------- | -------------------------------------------------- |
| Stored fields, `.lead.id`, `.teachers \| any(.id == …)` | Nothing                                            |
| A computed field (`.headTeacher`)                       | `snapshot: true`                                   |
| A field of a `linksTo` marked `searchable` (`.lead.handle`) | `snapshot: true`                               |
| Fields behind a `linksToMany`, a non-`searchable` link, a link inside a contained value or a linked card, a computed value inside a list, a query-backed field, or `instance()` of a computed field | **Unreadable** — no snapshot holds them |

```json
{ "operation": "read", "where": { "bxl": ".headTeacher == actor()", "snapshot": true } }
```

A predicate that reads a value from the second or third row without the
annotation, or a value from the last row in any form, records
`unsnapshotted-policy-read`, and the grant is inactive in both lanes. An
annotated predicate that reads only stored values compiles as an ordinary one.

What a snapshot read costs:

- **It is as fresh as the index.** The indexed values trail a write until that
  write is indexed. A card that is not indexed, or whose index row is an error,
  admits nothing through a snapshot grant.
- **Computed values always come from the index**, even when the stored JSON holds
  a value under the same key.
- **A linked card's fields count only while the stored link still names the
  card the index expanded.**
- **No create** — §4.

Each decision a snapshot grant makes at the gate or under the write lock is
logged as `policy-snapshot-read` on the realm's `boxel:operations` channel,
naming the grant and the rule's type, so an operator can count how often a
realm leans on index-time values. A capability check logs nothing, and an
explain logs its decisions marked `hypothetical`.

Whether a given grant may rest on index-time values is a judgment about how
stale a decision may be. Make it per grant (§14).
