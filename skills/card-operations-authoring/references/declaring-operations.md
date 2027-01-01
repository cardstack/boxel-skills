# Declaring Card Operations (`@operation`)

## 2. Declaring

`@operation static <name> = { base, … }` on a `CardDef`. The `base` names the
built-in behavior the operation builds on; the name is what a caller invokes.
The two are read separately, so a `delete` declared on `transform` is a soft
delete: asking that card to delete itself archives it.

### The base operations

| Base                  | What it does                                                        | Carried by |
| --------------------- | ------------------------------------------------------------------- | ---------- |
| `read`                | Serves the card's indexed document                                   | cards, files |
| `readSource`          | Serves the bytes stored at the URL                                   | cards, files |
| `create`              | Mints a new card — type-scoped                                       | cards      |
| `update`              | Merges field values and replaces links                               | cards, files |
| `delete`              | Removes the card                                                     | cards      |
| `query`               | A saved search, run by the search engine                             | cards      |
| `transform`           | Runs a program over the card's stored document                       | cards      |
| `appendContainsMany`  | Appends into a `containsMany` by editing stored JSON, without loading the document | cards |
| `appendLine`          | Appends one newline-terminated line to a text file                   | files      |
| `explain`             | Answers what a realm's policy decides for an actor, card and operation, invoking nothing | a card that declares it (a `RealmPolicy`) |
| `validate`            | Answers what a policy card compiles to                               | a card that declares it (a `RealmPolicy`, a `RealmConfig`) |
| `callApi`             | Sends a declared request to an outside service and answers with its response | a card that declares it |

A def carries `explain` and `validate` only where a card declares an
operation on them, and each must be `nonGrantable` (`realm-policy-authoring`
§9, §10, §11).

`readSource` is **not declarable** under any name or as any `base`: the realm
answers it before it would consult a stored definition, so a declaration under
it would never be reached.

**A file's operations are the ones its class declares, and its class comes from
its extension.** The platform maps each file extension to a base file class, and
a realm does not configure it. Two of those classes carry a declared operation:
every stored `.log` is `LogFile` and every stored `.jsonl` is `JSONLFile`, and
each declares `record`, an `appendLine` whose line the realm composes rather
than the caller:

```ts
// @cardstack/base/log-file-def
export class LogFile extends TextFileDef {
  @operation static record = {
    base: 'appendLine',
    params: { what: StringField },
    input: bxl`. + { line: (TEXT(NOW(); "yyyy-mm-dd hh:mm:ss") + " " + actor() + " " + params("what")) }`,
  } satisfies OperationDeclaration;
}
```

`JSONLFile.record` takes the same `what` and appends
`{"at": …, "actor": …, "what": …}` as one line, so the file stays parseable
entry by entry. Link the file with the class that declares the operation, and
invoke it by name on the linked instance:

```ts
@field auditLog = linksTo(LogFile);
```

```ts
b.on(this.record.auditLog).record({ what: 'transferred to intensive care' });
```

The linked instance is a `LogFile` because its extension says so, whatever
class the field names. Naming `LogFile` (not `TextFileDef` or `FileDef`) on the
field is what types `record` on the linked value and keeps the file picker to
`.log` files. The base `update` and `appendLine` stay available on every file
alongside it.

**A declaration on your own `FileDef` subclass is unreachable rather than
broken.** No stored file resolves to an author's subclass, so an operation
declared on one lowers, indexes, and is never found by name — and the instance
carries no such member either, so the call throws before any request is made.
For an append-only record, store it as a `.log` or `.jsonl` and use `record`;
for anything the realm must compute on a card, declare the operation on the
card.

The names `atomic`, `on`, `find`, `parallel` and `serial` belong to the
invocation surface and cannot name an operation. Nor can `query`: it is the
name an ad-hoc search is invoked and granted under, so a saved search declared
under it would share that grant with every filter a caller writes over the
type — the `query` base is declarable, under any other name. Neither can a name
that already
resolves on the class, such as `displayName` — except an inherited operation of
the same name, which is how a subclass overrides one.

### `create`, `update` and `delete` — what every write route runs

A type that declares `create`, `update` or `delete` changes more than
`operations()`. Every route that writes a card carries the write out as the
operation its verb is named for, as the card's type declares it: the card+json
`POST`, `PATCH` and `DELETE`, `/_atomic`, the card+source write and removal,
and an automation run's writes. The host saves and deletes cards through those
routes, so a `delete` declared on `transform` archives the card when a user
picks Delete. The most specific declaration in the card's adoption chain runs,
for a realm writer and for a caller a grant admits alike (§6).

- **A route's payload is the card resource it was sent** — `attributes`,
  `relationships`, `meta` — not a params object. A declared `create` or
  `update` with `params` reads them out of that resource in its `input`;
  `` bxl`{body: (.attributes.body // .body)}` `` serves a route and an
  `operations()` call alike.
- **A declared `create` decides where the new card lands.** A `POST`, an
  `/_atomic` add or a card+source write of a new card lands where the `create`
  mints it, and nothing is written at the path the request names. The answer
  carries the minted `id` (on card+source, the `Location` header).
- **Each route answers as it always does.** A `PATCH` answers with the card as
  the declaration left it, and a `DELETE` answers 204 though the card was only
  withdrawn. An `output` would reshape the `/_operations` answer alone, so the
  decorator refuses one on a card's `create`, `update` or `delete` (§4).
- **The declaration writes that card alone.** A card+json write that
  side-loads cards in `included` is refused with 400 for every caller; send
  each side-loaded card as a create of its own.
- **A declaration that adds only description** — a `label`, `nonGrantable`,
  `optimistic` — leaves the route's own write in place: the card+json merge and
  its side-loads, the bytes a card+source write was sent.
- **A name the route can't carry out on the card it names is refused**, and
  nothing is written (a card+json write answers 405): an `update` or `delete`
  declared on a behavior that writes nothing, such as `read`, or on a
  `create`, which leaves a new card rather than changing the one named.

### `callApi` — a request to an outside service

The request is data. The realm server builds it from the declaration and the
invocation and sends it through its guarded outbound client. Nothing of the
card runs at call time.

```ts
import StringField from '@cardstack/base/string';
import {
  bxl,
  instance,
  operation,
  params,
  type OperationDeclaration,
} from '@cardstack/base/operations';

export class Repository extends CardDef {
  @field owner = contains(StringField);
  @field name = contains(StringField);

  @operation static openIssues = {
    base: 'callApi',
    label: 'List the open issues in this repository',
    params: { label: StringField },
    url: 'https://api.github.com/repos/{owner}/{repo}/issues',
    path: { owner: instance('owner'), repo: instance('name') },
    query: { state: 'open', labels: params('label') },
    headers: { accept: 'application/vnd.github+json' },
    output: bxl`{status: .status, issues: .body}`,
  } satisfies OperationDeclaration;
}
```

```ts
let { status, issues } = await operations(repo).openIssues({ label: 'bug' });
```

| Key        | What it is                                                                 |
| ---------- | -------------------------------------------------------------------------- |
| `url`      | Absolute `https:`, one host written out in full (no `*`). A whole path segment written `{name}` is filled from `path`; nothing else in the URL is filled |
| `path`     | The value for each `{name}` segment. Each fills exactly one segment, encoded, so `../x` stays one segment |
| `query`    | Query-string parameters, appended and encoded                              |
| `headers`  | Header values. `X-Boxel-*` headers are never sent                          |
| `json`     | A JSON body, sent as `application/json`                                    |
| `graphql`  | `{ document, variables }`: a fixed document string, every value passed as a variable |
| `form`     | A form body, `{ name: value }`, sent as `application/x-www-form-urlencoded`, for an API that takes only that (Twilio, Stripe). See below |
| `method`   | `GET`, `POST`, `PUT`, `PATCH` or `DELETE`. Absent: `GET`, or `POST` when there is a body |
| `perInstance` | Optional. `true` when each card needs its own approval (one webhook URL per channel card). Approved from the card (`cardId`), never the type; `keyReadiness` on the type answers `undefined` |
| `keyKind`  | Optional. The kind of key the slots take: `'static'` (a key or token pasted as it is), `'google-service-account'` (a Google service account's key file, from which Boxel mints Google access tokens) or `'oauth'` (an account connected through a sign-in app), for every slot or by slot name (`{ token: 'oauth' }`; an unnamed slot is `userKey` or `apiKey`). Only a key of that kind is approved for the slot, and the secure window asks for that kind when the user adds one. Absent, any kind may be approved — see [`api-integrations`](../../api-integrations/SKILL.md) |
| `output`   | Optional. Maps the response, `{status, headers, body}`, to the object the caller gets back — an object, never a list or a bare value |

A request carries one body: `json`, `graphql` or `form`. The body's content
type is set for you unless `headers` sets one.

**A form body** maps each field name to its value. A value may be text, a
number, a boolean, a typed reference, or objects and lists of those, and
objects and lists are named the way Stripe and Twilio read them:

```ts
import { JsonField } from '@cardstack/base/json-field';
import {
  actor,
  operation,
  params,
  realmConfig,
  type OperationDeclaration,
} from '@cardstack/base/operations';

@operation static startCheckout = {
  base: 'callApi',
  label: 'Start a checkout for the chosen prices',
  params: { lines: JsonField },
  url: 'https://api.stripe.com/v1/checkout/sessions',
  headers: { authorization: 'Bearer {{apiKey}}' },
  form: {
    mode: 'payment',
    success_url: realmConfig('checkoutDoneURL'),
    line_items: params('lines'), // [{price, quantity}, …]
    metadata: { buyer: actor() },
    'expand[]': ['line_items'],
  },
} satisfies OperationDeclaration;
```

| Value                         | Sent as                                                   |
| ----------------------------- | --------------------------------------------------------- |
| text, a number or a boolean   | `name=value`                                              |
| an object                     | `name[member]=…` for each member                          |
| a field's list of text, numbers or booleans | the name once per item: `MediaUrl=a&MediaUrl=b`; name the field `expand[]` for an API that wants `expand[]=a&expand[]=b` |
| a list of objects             | numbered: `line_items[0][price]=…&line_items[0][quantity]=…` |
| a list inside an object or a list | numbered, whatever its items are: `line_items[0][tax_rates][0]=…&line_items[0][tax_rates][1]=…` |
| `null`, an empty list or an empty object | left out                           |

A param can hold a list of any length, so one operation covers every length
rather than one operation per length. A form has no way to send an empty list,
so a card should not call with one where the API requires the field. No name
in a form, a field's or a member's, holds a slot: names are sent as written.
Fields, and an object's members, are sent in the order of their names, not the
order they are written in; a list keeps its order.

Values are the typed references (`params()`, `actor()`, `realmConfig()`,
`instance()`). Invoked on an instance, `instance('field')` reads the card's
indexed fields, computed ones included. Invoked on the type —
`operations(Repository).openIssues(…, { realm })` — there is no card, so only
the payload, the caller and the realm's settings are in scope, and an
`instance()` is refused.

**A request goes to `https:`.** The realm server refuses to send one over
plain `http:` — `guard-refused` — except to a local host in development.

**Where the request goes is its destination**: the URL's origin and its path
up to the last `/` before the first `{name}` segment (or the path's last `/`
when it has none), written the way the URL parser writes it — host
lower-cased, default port dropped, `..` resolved. `url:
'https://api.github.com/repos/{owner}/{repo}/issues'` goes to
`https://api.github.com/repos/`. Every request the operation builds must stay
under its destination, so put the fixed part of the path before the first
`{name}`: the destination then says as much as it can about where the request
goes.

**The answer is the vendor's response, whatever its status.** A 404 or a 500
from the API comes back as `{status, headers, body}` for the card to read, not
as a refusal. `body` is parsed JSON when the API sends JSON and text
otherwise. `headers` carries only the ones that describe the body
(`content-type`, `etag`, `cache-control`, `link`, `location`, `retry-after`,
rate-limit headers and the like), never `set-cookie`.

**A request that needs a key is sent only as its key's owner approved.** The
declaration grammar has credential slots — `{{userKey}}` for the invoking
user's key, `{{apiKey}}` for one the realm holds, `{{apiKey:name}}` for a named
one, `|basic` for the HTTP Basic form — written inside a header, query, `path`,
JSON body or form value string. A slot is filled only from an **approval**: the key's
owner approves the operation, in this realm, in Boxel's secure window (every
operation on the card at once; see [`api-keys`](../../api-keys/SKILL.md)), naming
which of their keys fills it. Until then the operation is refused
`binding-not-approved` and nothing is sent. The approval also says where the
operation runs: **On a schedule only**, or **On a schedule and when the card is opened** (where the window opened in the browser starts), which lets a card, the AI assistant or the CLI invoke it
too, within the key's limits. Approved for automations only, an invocation
from a card, the assistant or the CLI is refused
`interactive-use-not-approved`. An automation is an Automation card whose
script the realm server runs on the card's schedule, as the person who
switched it on ([`automation-authoring`](../../automation-authoring/SKILL.md));
the card that declares the operation declares no schedule. A card that
calls the operation itself is a live card, and any card the user opens, from
any realm, can invoke an operation approved for interactive use and read the
response, since card code is not sandboxed per realm origin. So private data
takes the automation shape: the card renders fields an automation writes.
[`api-integrations`](../../api-integrations/SKILL.md) §2 shows both shapes. An
operation with no slot works without any approval. The slot rules lowering
enforces are in §4.

**A user keeps their own keys in Boxel's secure window or the Boxel CLI,
never in a card.** Not in a field, a card's source, `realm.json` or the chat.
In the app, a card or the assistant opens the secure window with the
`open-secure-window` tool ([`api-keys`](../../api-keys/SKILL.md)). A key belongs to the user,
not to a realm. The realm server stores it sealed and never hands the value
back; `replace` swaps in a new value. A share puts a reference to one of the
user's keys into a realm they write to:

```sh
boxel keys sign-in                                   # once: lets this CLI change keys
boxel keys status                                    # whether it can
boxel keys add <name>                                # masked prompt; --stdin or --key-file without a terminal; --anonymous [--anonymous-cap <calls>] [--anonymous-monthly-cap <calls>] lets people who aren't signed in use it
boxel keys anonymous <name> on|off [--cap <calls>] [--monthly-cap <calls>]   # whether people who aren't signed in may use the key, where a workspace's policy opens calls to them
boxel keys add <name> --kind google-service-account --key-file <file> --scope <scope>  # a Google service account
boxel keys share <name> --realm <url> [--as <label>] # into a realm they write to; where its policy opens calls to visitors, warns they will use the key, and refuses a key that doesn't allow it
boxel keys list                                      # their keys, never a value
boxel keys show <name>                               # one key and the shares it's in
boxel keys shares --realm <url>                      # a realm's shares, for its writers
boxel keys add <name> --kind oauth-client --client-id <id> --authorize-url <url> --token-url <url> --scopes <scope> --api-host <url>  # an OAuth app
boxel keys clients [--realm <url>]                   # the OAuth apps they can connect through
boxel keys connect <name> --client <app> [--realm <url>]  # sign in at the service in the browser
```

`replace`, `delete` (`--yes` without a terminal), `unshare` and `swap` (put
one of their keys into a realm's suspended share) work alike. On a profile
signed in with OAuth none of these runs without a terminal, `keys sign-in`
included (below).

**A stored or shared key fills nothing by itself.** Approving the operation in
the secure window is what names a key for a slot. Storing or sharing a key
without that approval leaves a slotted operation refused
`binding-not-approved`.

**From the CLI, changing a key needs a browser sign-in.** `boxel profile list` shows how the
active profile signed in (`Sign-in: Matrix` or `Sign-in: OAuth`).

- **Signed in with Matrix:** the CLI keeps a sign-in to manage keys. A profile
  signed in with Matrix through the browser already has one;
  otherwise `boxel keys sign-in` opens Boxel's sign-in in the browser and
  waits. Run at a terminal, a change that finds no sign-in opens it itself;
  run without one, it refuses and says to run `boxel keys sign-in`.
  `boxel keys status` says which.
- **Signed in with OAuth:** every `boxel keys` command, `list` and `show`
  included, opens a browser sign-in for that one command and keeps nothing
  (`keys sign-in` and `keys status` only say so). Without a terminal it
  refuses, so you can't run it from your own shell. Give the user the
  commands to run in their own terminal. Say first that each one asks them to
  sign in in the browser, and ask for as few as the task needs: the `share` or
  `connect` itself, not a `list` beforehand to check. Don't switch or add a
  profile to get round it: which sign-in to use is the user's call. In the
  app, the user adds and shares keys in the secure window instead.

**Who types the value.** Never ask for a key's value, repeat it, or put it in
a command line.

- In Claude Code, have the user run `boxel keys add <name>` (or `replace`) in
  their own terminal, or, on a profile signed in with Matrix, run it yourself
  with `--key-file <path>` for a file the user names. The other commands you
  can run on a profile signed in with Matrix.
- In the app, open the secure window with the `open-secure-window` tool
  ([`api-keys`](../../api-keys/SKILL.md)); the user types the value there.

**A Google service account is a key whose token is what gets sent.** The
slot rules above apply unchanged: an operation carrying a slot is sent only
as its approval allows. What a service account changes is
what the slot would hold. The user stores the account's JSON key file as a
key of its own kind, and Google's API is sent a short-lived access token made
from it, never the file. So a Google request is declared like any other, with
the slot where Google takes a bearer token:

```ts
@operation static readRange = {
  base: 'callApi',
  label: 'Read a range of this spreadsheet',
  params: { range: StringField },
  url: 'https://sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}',
  path: { id: instance('spreadsheetId'), range: params('range') },
  headers: { authorization: 'Bearer {{userKey}}' },
  output: bxl`{status: .status, values: .body.values}`,
} satisfies OperationDeclaration;
```

- **Each Google host is its own destination.** `sheets.googleapis.com` and
  `drive.googleapis.com` are different destinations, and nothing covers
  `*.googleapis.com`, so a card that calls both declares an operation for
  each.
- **Scopes belong to the key, not the card.** Say in the card which scopes it
  needs (`https://www.googleapis.com/auth/spreadsheets.readonly`, …) so the
  user enters a key that has them. A token without the scope gets Google's own
  403, which comes back as the response.
- **Never call the token endpoint yourself.** An operation addressed to
  `https://oauth2.googleapis.com/token` is refused `guard-refused`, with or
  without a key.
- **Where the slot is filled from a service account, a key Google refuses**
  (revoked, deleted, a disabled account, a subject the service account can't
  act as) is refused `credential-rejected`, and nothing reaches the API; the
  message says the owner replaces the key, and `err.meta.reason` is
  `rejected`. The same code comes when Google's token endpoint kept failing,
  with `err.meta.reason` `unavailable`, and the message says asking again
  later may work. Branch on the code and the reason; show the message.
- **Entering one.** In the secure window, the user chooses the key file under
  **Google service account**, which a card that declares
  `keyKind: 'google-service-account'` asks for without a choice. From a terminal:
  `boxel keys add <name> --kind google-service-account --key-file <path>
--scope <scope> [--scope <scope>] [--subject <email>]`. `replace` takes a new
  key file with `--scope` (and `--subject`) the same way. The key file is read
  from a file or `--stdin`, never typed.

**Never during a render.** A template that invokes a `callApi` while the card
renders is refused `not-during-render`: a render is replayed and shared, so it
may not send requests for whoever is looking. Invoke one from an action — a
click, a command, an agent.

A `callApi` travels on a write request, so the caller needs write permission
on the realm or a policy grant for the operation. It takes no
`transformations`.

**Lint the module after uploading it, before approving or invoking.** A
`label` is at most 80 characters (§2). The `@operation` decorator throws for
a label it refuses, so the module fails to load, the realm holds no
definition for the type, and every operation on it disappears, not only the
one with the long label. Each refusal then reads as a missing type:
`boxel keys approve` answers `Refused (HTTP 404): no such realm, card or
operation`, and `boxel operations invoke` answers `target-not-found` on the
type or `unknown-operation` on a card of it. A problem lowering finds in the
request itself (§4) leaves the type in place and makes only that operation
invalid. `approve` leaves an invalid operation out of the batch, so naming
it answers that it has nothing to approve, and invoking it is refused
`invalid-operation`. `boxel lint <module file> --realm <url>` reports both
kinds as `@cardstack/boxel-operations/call-api` errors, so run it before the
approval:

```sh
boxel lint my-service.gts --realm <url>
boxel keys approve "<share label>" --operation my-service#MyService --realm <url>
```

### `params` — the payload schema

Field classes for scalars, `linkTo(CardClass)` for a card identity:

```ts
params: {
  question: StringField,
  deltaMg: NumberField,
  clinician: linkTo(Clinician),
}
```

The schema is the single source for the payload's TypeScript type, for checking
`params('…')` references, and for the endpoint's validation. That validation
checks presence, not type: every declared param must be in the payload or be
supplied by `input` (send `null` for an optional scalar), and a scalar is never
checked against its field class. A transform also refuses an undeclared key and
a non-JSON value; a create or append ignores extra keys and writes whatever
value it was given.

A `linkTo` param accepts a saved card's URL, or — inside a batch — the handle
of a card the same batch is minting. On a create or transform it is never
`null` (400 `invalid-params`), so keep an optional link out of the declaration
and set it afterwards; a `null` inside an `appendContainsMany` item is stored
as an empty link.

Only JSON crosses the wire (as of 2026-10): a `Date` passed for a `DateField`
param arrives as `{}` inside `atomic()` and as an ISO datetime outside it, and
`DateField`'s `yyyy-MM-dd` parser rejects both, so the card breaks at render.
Declare a date param as `StringField` and pass `'YYYY-MM-DD'`; `fill` copies it
into the `DateField`.

### The typed references

Values known only at invocation are written as markers. They are ordinary
function calls, not interpolation syntax:

| Marker                | Resolves to                                                      |
| --------------------- | ----------------------------------------------------------------- |
| `params('key')`       | That member of the request payload                                 |
| `actor()`             | The caller's Matrix user id — **only** that                        |
| `instance()`          | The target's own stored values — its `id` and its attributes      |
| `realmConfig('key')`  | A setting from the realm's `config` on `realm.json`                |
| `card(…)`             | A link identity, from a URL or another marker                      |

`actor()` takes no argument and **is not a card**. It belongs in text fields and
query filters. A link to the person acting is a `params` member declared
`linkTo(Person)` — an `actor()` where a card identity belongs is refused.

`realmConfig` is what lets one card type read a value that differs per realm — an
approver, a threshold, a default — without hard-coding it. A realm that
configures no such setting refuses the invocation rather than resolving the
marker to nothing.

A `realmConfig` value is set in `realm.json`'s `config`. From a boxel-cli
profile signed in with OAuth the realm refuses that change: write out the
`config` entries and ask the user to set them in the Boxel app, as
[`realm-policy-authoring`](../../realm-policy-authoring/SKILL.md) §1 ("From a
boxel-cli profile signed in with OAuth") describes.

### The sugar clauses

Each base accepts its own:

```ts
// transform: append, assert, set
@operation static addConsultant = {
  base: 'transform',
  params: { clinician: linkTo(Clinician) },
  assert: {
    unique: 'consultTeam',
    by: params('clinician'),
    snapshot: true,
    message: 'That clinician is already on this consult team',
  },
  append: { to: 'consultTeam', value: card(params('clinician')) },
} satisfies OperationDeclaration;

// create: of (required), fill
@operation static requestConsult = {
  base: 'create',
  of: ConsultRequest,
  params: { specialty: StringField, question: StringField },
  fill: {
    specialty: params('specialty'),
    status: 'requested',
    requestedBy: actor(),
    patient: instance('id'),
  },
} satisfies OperationDeclaration;

// appendContainsMany: field + item, or fields mapping each name to its item
@operation static recordVitals = {
  base: 'appendContainsMany',
  field: 'vitals',
  params: { heartRate: NumberField },
  item: { heartRate: params('heartRate'), recordedBy: actor() },
} satisfies OperationDeclaration;

// query: query (required)
@operation static admittedOnUnit = {
  base: 'query',
  params: { careUnit: StringField },
  query: {
    filter: {
      on: () => PatientRecord,
      eq: { careUnit: params('careUnit'), status: 'admitted' },
    },
    sort: [{ on: () => PatientRecord, by: 'patientName', direction: 'asc' }],
  },
} satisfies OperationDeclaration;
```

A class that filters on itself takes the thunk form `() => PatientRecord`,
because the class binding is not initialized while its own statics are built.
`of` and `linkTo()` take the same form (`of: () => Launch`) for a class
declared later in the module.

`append` adds to a collection; cardinality comes from the field type, so the
declaration names the field and the value and nothing else. `set` writes field
values. `assert` guards **data state** — it is never an authorization check.

`fill` and `set` differ only in which base carries them: `fill` populates a new
card, `set` writes an existing one.

### Where a create stores its card

A `create` declaration takes two more keys, which say where its card lands
rather than what it holds:

```ts
@operation static submit = {
  base: 'create',
  of: () => Submission,
  params: { title: StringField },
  fill: { title: params('title') },
  directory: { setting: 'submissionDirectory', default: 'submissions/' },
  allowCreationPath: true,
} satisfies OperationDeclaration;
```

- **`directory`** names the realm setting the directory is read from (in
  `realm.json`'s `config`, as `realmConfig()` reads it) and the directory used
  where the realm doesn't set it. The card lands at
  `<directory>/<Type>/<id>.json` whenever the caller names neither a directory
  nor a creation path. A directory ends in `/`, and `/` is the root. A realm
  setting that isn't a directory, or a directory where the realm ignores the
  card's file, refuses the create with 400 naming the setting, and never falls
  back to the default. A default that isn't a directory makes the decorator
  throw.
- **`allowCreationPath: true`** lets a caller who can't read the realm name the
  path the card is stored at. A caller who can read the realm may always name
  one. Opting in accepts that such a caller learns whether a path is taken.

Both keys are legal only on a `create`: the decorator throws on either one
anywhere else, and lowering records `invalid-create-placement` (§4).

**A creation path** is an `/_operations` create entry's `boxel:creationPath`,
beside `boxel:name`. The card is stored at `<path>.json`, with no type
directory, and later entries in the batch still link to it by `lid`:

```json
{ "op": "invoke", "boxel:name": "submit", "boxel:creationPath": "blog/my-first-post", "data": { … } }
```

A taken path answers 409, and so does a second create in the same batch at a
path an earlier entry writes. `.` or `..` segments (percent-encoded too), an
empty segment, a leading `/`, `\`, `?` or `#` answer 400, as does a last
segment ending in a file's extension: a creation path leaves off `.json`. A
path beneath a file the realm holds, or beneath one another entry writes,
answers 400 `Conflicting entries` (409 `path-clash` in an automation run), as
does `boxel:creationPath` on an entry that doesn't create. No grant admits a
creation path naming the realm's config card or a policy card. A caller who can't read
the realm naming one on a create without `allowCreationPath` gets 403. Any
refusal writes nothing in the batch.

A realm policy judges a create at the path its card lands at, so a path-scoped
create grant admits it only there (`realm-policy-authoring` §4).

### `input` — a value the caller cannot forge

`input` runs first, over the payload the caller sent, and produces the payload
the operation uses — so a value it supplies satisfies a declared param the
caller left out. It reads `.` (that payload), `params()`, `actor()` and
`realmConfig()`.

That is the difference between a log the caller writes and a log the realm
keeps. An `appendLine` declaring a `line` param hands the whole line to the
caller, including the part naming who wrote it; an `input` program composes the
line where a caller cannot reach it.

Two things to get right, both quiet when wrong:

- **`. +` merges into the payload; a bare object replaces it.** Writing
  `{ line: … }` on its own drops every declared param.
- **`NOW()` answers a spreadsheet serial, not a timestamp.** Format it —
  `TEXT(NOW(); "yyyy-mm-dd hh:mm:ss")` — or the line carries a number like
  `46023.518`.

`input` is accepted on every base, including the two appends and a file's
`update`, which carry no `transformations` program at all. So it is the only
stage that can stamp a realm-supplied value into an appended line.

### The raw escape hatch

For work the clauses do not express, a `transformations` program:

```ts
@operation static titrateDose = {
  base: 'transform',
  params: { medication: StringField, deltaMg: NumberField },
  transformations: bxl`
    assert(
      .status == "admitted";
      "A dose is titrated only while the patient is admitted"
    );
    (.medications[] | select(.name == params("medication")) | .doseMg)
      |= . + params("deltaMg");
  `,
} satisfies OperationDeclaration;
```

`|= . + …` reads the value the realm holds and moves it, so two callers
titrating at once compose instead of the second overwriting the first. Removing
an item needs a program too — `del(… | select(…))` — since no clause expresses
it.

The `bxl` tag **takes no substitutions**. A program reads the payload, the
caller and the target through the `params()`, `actor()`, `instance()` and
`realmConfig()` builtins rather than having values spliced into its text.

It is a different tag from the `bxl` a computed field uses, which comes from
`@cardstack/bxl`. Neither works in the other's place, and importing both as
`bxl` is a duplicate declaration, so a card with a computed field and a program
renames this one:

```ts
import { CardDef, contains, field } from '@cardstack/base/card-api';
import {
  bxl as program,
  instance,
  operation,
  type OperationDeclaration,
} from '@cardstack/base/operations';
import StringField from '@cardstack/base/string';
import { bxl } from '@cardstack/bxl';

export class Repository extends CardDef {
  @field owner = contains(StringField);
  @field name = contains(StringField);
  @field cardTitle = contains(StringField, {
    computeVia: bxl`Owner & "/" & Name`,
  });

  @operation static openIssues = {
    base: 'callApi',
    label: 'List the open issues in this repository',
    url: 'https://api.github.com/repos/{owner}/{repo}/issues',
    path: { owner: instance('owner'), repo: instance('name') },
    output: program`{status: .status, issues: .body}`,
  } satisfies OperationDeclaration;
}
```

A declaration expresses its work with clauses **or** with a program, never both.
The two appends and a file's `update` edit stored bytes rather than running a
program over a document, so they carry no `transformations` at all. A create
runs none either (as of 2026-10): `of` + `transformations` lowers with no
finding and the program is stored but never reached, and an `input` program
cannot `assert`. To guard a new record, create it as a draft
(`fill: { status: 'draft' }`) and put the rules on a named `transform` that
asserts over the stored card and then sets the status — both in one `atomic()`
batch when they must land together.

### `links` — how much of the link graph an answer carries

A `read` or a `query` may declare how much of the card's link graph its answer
carries. Absent means `full`.

| `links`          | The answer                                                                                         | Declarable on    |
| ---------------- | -------------------------------------------------------------------------------------------------- | ---------------- |
| `full` (default) | Relationships name their targets, and the transitive closure of linked cards is assembled into `included` — with the results of the query-backed fields of the card the document is about | `read`, `query`  |
| `ids`            | Relationships name their targets and nothing is assembled; a consumer fetches each target on its own request | `read`, `query`  |
| `none`           | No relationship data at all, named or assembled                                                     | `query` only     |

```ts
@operation static read = {
  base: 'read',
  links: 'ids',
} satisfies OperationDeclaration;

@operation static rosterNames = {
  base: 'query',
  links: 'none',
  query: { filter: { on: () => Roster, eq: { term: 'fall' } } },
} satisfies OperationDeclaration;
```

**`none` is a query's strategy, never a read's.** A read's strategy governs the
card's plain `GET` too, and that is what the host loads a card with to render
and edit it. Under `none` the host would show the card's link fields empty, and
an edit to one would save what the editor showed **over the stored links** it
was never shown — a `linksToMany` edit replaces the whole list. `ids` is the
value to reach for to narrow a read: it still names each target, so the host
shows and edits the links and fetches each target itself. A query's `none` rows
carry no such risk, because the host never adopts them as live cards: each is
marked `meta.relationshipsWithheld: true` and renders from its HTML or loads
the card through its own read.

**On a `read`, a strategy governs only reads rooted at the declaring card.** A
linked card's own declaration is never consulted: a `full` read carries a
linked card whole — its relationships and what they link to — even when that
card's type declares `ids` for itself.

**On a `query`, it governs every result row alike**, whatever each row's type
says in its own `read`. It narrows each row's card, never the entry the row is
delivered in: the row still names its card and still carries its prerendered
HTML, which draws the links whatever the strategy. A search run by a render is
exempt and keeps each row's stored links, because what it draws becomes part of
the rendering card's own HTML.

**An ad-hoc search has no declaration, so nothing narrows it below what the
request asks for.** No declaration narrows a `_search` or
`_federated-search`; only a declared, named query does.

**The request may narrow further, never wider.** When the realm sheds load, or
a consumer asks for links only, the request asks for `ids`; the realm serves
whichever of the request and the declaration withholds more.

`links` governs **assembly, not derivation**. A computed value that derives
from a linked card is computed when the card is indexed, lives in the card's
own attributes, and is served under every strategy.

### `html` — formats served data-only

A `read` or a `query` may mark prerendered formats `unshareable`. Absent, every
format is shareable.

```ts
@operation static read = {
  base: 'read',
  html: { isolated: 'unshareable', embedded: 'unshareable' },
} satisfies OperationDeclaration;
```

The formats are `embedded`, `fitted`, `atom`, `head` and `isolated`, each
`shareable` or `unshareable`; a format left out is shareable. An unshareable
format serves that row **data-only, to every caller**: its prerendered HTML is
withheld, its data is not, and a consumer renders the card from its data.

**This can't be per-caller.** Prerendered HTML is rendered once per card and
format, under the realm's own authority, and shared by every viewer. A format
whose template draws a linked card bakes that card's content into the one
shared markup, so serving it hands the linked content to whoever receives it.
Nothing is rendered a second time or per caller; the format's markup is simply
withheld.

- **On a `read`** — the type's operation named `read`; an `html` on any other
  `read`-based operation is never consulted — it governs reads rooted at the
  card: its single-card HTML
  read, the last-known-good markup an errored read carries, and the markup a
  host-mode page for the card is served with.
- **On a `query`** it governs every row alike, whatever each row's type
  declares — the rule `links` follows. An ad-hoc search declares nothing and
  serves every format's markup. A search run by a render is exempt.

It is a claim about what a format draws, not a mechanism. An edit that starts
drawing a linked card in a format left shareable falsifies it silently — the
realm's policy reach warnings are what notice (see
[`realm-policy-authoring`](../../realm-policy-authoring/SKILL.md) §9).

**A declaration applies uniformly.** The same request answers a realm writer
and a caller a policy grant admitted with the same document: `links` and `html`
are properties of the operation, never of how the caller was authorized.

### `label` — what a person sees

Any declaration, on any base, may carry a `label`: a short, plain-text phrase
for people. It is stored on the operation's definition as data, for anything
that presents the operation to a person to read.

```ts
@operation static listOpenPRs = {
  base: 'query',
  label: 'List your open pull requests',
  query: { filter: { on: () => PullRequest, eq: { state: 'open' } } },
} satisfies OperationDeclaration;
```

Write it as what the person is agreeing to, or about to do: "List your open
pull requests", "Archive this inbox", "Add a line to the audit log". Keep it
short and plain, and make it true of the request. A label changes nothing
about what an operation does.

**When your card shows an operation to someone, show its label beside the
request, never instead of it.** The label is the author's description, so show
what the operation does as well; a label that makes a write sound like a read
only teaches the person to distrust it.

An operation without a label reads as its name split into words, with
acronyms kept together: `listOpenPRs` is "List open PRs", `getURL` is
"Get URL". `operationDisplayLabel` from `@cardstack/runtime-common` gives
either answer. Read the operation through `getOperations`, which merges what
every ancestor declared; a plain static read sees only the nearest class:

```ts
import { operationDisplayLabel } from '@cardstack/runtime-common';
import { getOperations } from '@cardstack/base/operations';

let shown = operationDisplayLabel(
  'listOpenPRs',
  getOperations(PullRequestInbox).listOpenPRs,
);
```

A label is refused, by the decorator when the class is defined and as
`invalid-label` when the module is indexed (§4), when it is:

- not a string, or nothing visible: empty, or only whitespace and invisible
  formatting characters;
- longer than 80 characters, counted as a person sees them, so a flag or an
  emoji sequence counts once;
- carrying markup (`<` or `>`);
- more than one line, or carrying any other control character;
- carrying a bidirectional control, which reorders how the text around it
  displays;
- not well-formed text: half of a surrogate pair with no other half.

### `optimistic`

A declaration may carry `optimistic`, and it is validated and stored on the
lowered operation. Nothing reads it, so setting it changes no behavior — write
it only to record an intent, never expecting an effect.

### `nonGrantable` — out of every policy grant

`nonGrantable: true` keeps an operation out of reach of every grant in a
realm's policy:

```ts
@operation static addToCareTeam = {
  base: 'transform',
  params: { memberId: StringField },
  append: { to: 'careTeamIds', value: params('memberId') },
  nonGrantable: true,
} satisfies OperationDeclaration;
```

The realm's own permissions are untouched: a realm writer still invokes it,
and so does a reader when it reads. Only a caller the realm admits through a
grant is refused, with the refusal a grant that does not hold gets (§5). A
policy grant naming it records `grants-authorization-infrastructure` and is
left out.

Mark an operation this way when it does either of two things:

- **It edits authorization-bearing state** — a field a policy's `where` reads
  to decide access, such as a care-team list. A grant on it would let whoever
  it admits widen their own access, and anyone else's.
- **Its answer should not reach a caller the realm admits only through a
  grant.** `explain` and `validate`, which answer what a policy decides and
  what it compiles to, always carry it; the decorator refuses either declared
  without it.

**The flag sticks.** It holds on the type that declares it and on every
subtype, and a subclass that redeclares the operation without it does not
make it grantable. Lowering keeps it on a declaration with findings too, so a
broken declaration never becomes grantable by breaking.

**A built-in is marked by redeclaring it under its own name:**

```ts
@operation static update = { base: 'update', nonGrantable: true };
```

A redeclaration with no clauses is the built-in behavior, so `update` and
`delete` (and a clause-free `appendContainsMany`) can be marked this way. The
built-in `create` can't: the decorator requires `of` on every `create`, and a
`create` with `of` is a declared create of that type, not the built-in one.
Every write route resolves its verb to the redeclaration (§2), so a marked
`update` or `delete` keeps a caller a grant admits from the card+json `PATCH`
or `DELETE` as well.
`readSource` and the name `query` cannot be declared, so neither can be marked.

The value must be a boolean. Anything else is refused by the decorator when
the class is defined.
