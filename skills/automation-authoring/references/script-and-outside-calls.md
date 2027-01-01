# Automation Scripts, Outside Services & Preview-Safe Calls

## The script

The script runs on the **automation surface**: the Realm Runner methods a `run-realm-code` script uses, minus everything that needs a person or a chat room, plus a console and run milestones. A run has no room and no one to ask.

| Methods                                                                                          | In a run                                                                        |
| ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------- |
| `realm.cards.search`, `realm.cards.get`, `realm.fs.readText`, `realm.fs.list`, `realm.fs.exists` | yes, in the automation's own workspace and the workspaces `realms` lists        |
| `realm.entries.search`                                                                           | yes, in the automation's own workspace and the workspaces `realms` lists        |
| `realm.fs.writeText`, `realm.fs.writeBytes`, `realm.fs.replace`, `realm.fs.copy`                 | yes, in the automation's own workspace and those `realms` lists with `write`; `realm.fs.writeText` writes the file whole, whether or not the file exists |
| `realm.cards.update`                                                                             | yes, in the automation's own workspace and those `realms` lists with `write`    |
| `realm.operations.invoke`, `realm.operations.invokeBatchOperation`                               | yes; a `callApi` only for an operation the card's `operations` names            |
| `realm.resolve`                                                                                  | yes, within `resolveCalls` and `aiCredits`                                      |
| `realm.transform`                                                                                | yes, with no limit on how many calls a run makes (_Reshaping data_, below)      |
| `realm.progress.plan`, `realm.progress.milestone`, `realm.progress.task`                         | only in a run                                                                   |
| `console.log`, `console.info`, `console.warn`, `console.error`                                   | only in a run                                                                   |
| `realm.fs.delete`, `realm.fs.download`                                                           | no                                                                              |
| `realm.web.search`, `realm.web.read`, `realm.images.generate`, `realm.capture`                   | no                                                                              |
| `realm.ask`, `realm.plan`, `realm.ui.*`, `room.*`, `realm.workspaces.*`, `realm.index.*`         | no                                                                              |
| `realm.automations.*`                                                                            | no                                                                              |

A method off the list isn't defined in a run at all, so a call to one throws a `TypeError`. A script that the assistant also runs by hand through `run-realm-code` to test works on both surfaces only when it guards the run-only calls (`globalThis.console?.log(...)`); write the automation's script for the automation surface, and test it with a Preview.

How a run differs from a `run-realm-code` call:

- **Every save waits for the end.** Boxel holds a run's writes aside while the script runs and saves them together when the script finishes, all or none, across every workspace the run writes. A run that throws, reaches a limit or runs out of time saves nothing. Inside the run, a read of a file the run wrote returns the run's version, but `realm.cards.search` reads the index as it stood when the run started: it misses a card the run created and matches a card on the values it held before the run changed them. Keep what the run wrote in the script's own variables rather than searching for it again.
- **A run can't write code or settings.** Boxel refuses a run's write to a module (`.gts`, `.ts`, `.gjs`, `.js`), `realm.json`, a `RealmPolicy` card or an Automation card (`forbidden-path`). An automation never rewrites its own script or card.
- **A run deletes nothing.** Mark a card done, archived or stale with a status field instead (_The workspace is the state_, below).
- **The card's limits replace the interactive ones.** No 20-file, 200-update, 100-transform or 55-second limit; `writes`, `seconds` and the other caps bound the run instead.
- **A script holds at most 1,000,000 characters**, ten times a `run-realm-code` call's 100,000. A script can't `import`, so a script that needs a library carries the library in its own text: keep it readable, not minified, so the run's log and error lines point at code a person can read. For an automation whose operations send a key, an edit to any part of the script, the library included, keeps the key approvals (_Calling an outside service_, step 3). One `run-realm-code` call can't write a script longer than its own limit, so write a longer one across calls: write the first part with `realm.fs.writeText`, ending in a marker line such as `// next part`; in each later call, `realm.fs.replace` the marker with the next part followed by the marker; in the last call, replace the marker with the last part alone.
- **A run holds at most 20,000,000 characters** of the files it reads and writes. Read a large workspace a page at a time and keep only what the run needs.
- **One file a run writes holds at most 5 MiB (5,242,880 bytes)**, as UTF-8, and a card's file at most 512 KiB; `realm.fs.writeBytes` writes at most 2,000,000 bytes in one file. `realm.fs.writeText`, `realm.fs.replace` and `realm.fs.copy` refuse a larger file before saving anything, and the error names the call, the limit, the path and the size: _"realm.fs.writeText can write at most 5 MiB in one file; the content for feed/2026-12-01.json is 6,120,448 bytes"_. Split a file that grows through the day, such as a feed that keeps every report of the day, before it gets near the limit: one file per day or per item, and a small index file listing them.
- **A failed `realm.fs` call's error names the call and its path**, as in _"realm.fs.writeText("feed/2026-12-01.json") failed: …"_, followed by the reason the workspace gave; an error that already names the call, like the size error above, comes as it is. Log the error's `message` in a `catch`, or let it end the run: the run's log and the Automation card show the same text.
- **Nothing pauses a run for a person.** A step that needs a decision belongs in the conversation before the automation is written, or in a card the run writes for the person to act on later.

### Reading another workspace

A script reaches a workspace `realms` lists by full URL. A relative path is always the automation's own workspace.

```js
const roster = 'https://app.boxel.ai/school/roster/';
const people = await realm.cards.search({
  realm: roster,
  filter: { type: { module: `${roster}person`, name: 'Person' } },
});
const calendar = await realm.fs.readText(`${roster}closures.csv`);
const person = await realm.cards.get(people.cards[0].id);
```

- `realm.cards.search` takes `realm` to search one listed workspace; without `realm` it searches the automation's own. `realm.entries.search` takes `realms`, which may name the automation's own workspace beside the listed ones.
- A card or file found in a listed workspace has its full URL as its `path`.
- `realm.cards.get` returns a listed workspace's card as data, with its computed fields, exactly as that workspace stores and indexes it.
- A write to a workspace listed with `read` throws, and so does `realm.fs.copy` from one. Read the cards or files the run needs, and write the values the run keeps into the automation's own cards, or a workspace listed with `write`, under paths built from the source's keys, so the next run finds them and compares. Don't save another workspace's card file as it is into a workspace with other modules: the card's relative `adoptsFrom` names a module that workspace may not have.

### Writing to another workspace

A workspace listed with `write` takes the same writes as the automation's own, by full URL:

```js
const attendance = 'https://app.boxel.ai/school/attendance/';
// A new card adopts the attendance workspace's own Student type, by its full
// URL, so the card reads the same however the workspace is reached.
const studentCard = (person) => ({
  data: {
    type: 'card',
    attributes: { name: person.attributes.name },
    meta: { adoptsFrom: { module: `${attendance}student`, name: 'Student' } },
  },
});
for (const person of people.cards) {
  const key = person.id.split('/').pop();
  const path = `${attendance}Student/${key}.json`;
  if (!(await realm.fs.exists(path))) {
    await realm.fs.writeText(path, JSON.stringify(studentCard(person), null, 2));
    continue;
  }
  // Compare first: an update saves the card, and counts against `writes`,
  // even when no value changed.
  const student = await realm.cards.get(path);
  if (student.attributes.name !== person.attributes.name) {
    await realm.cards.update(path, { name: person.attributes.name });
  }
}
```

- `realm.fs.writeText`, `writeBytes`, `replace`, `copy` and `realm.cards.update` take a URL in a workspace listed with `write`, and answer that URL as `path`. A read of a file the run wrote there returns the run's version, as in the automation's own workspace.
- **Keep every cross-workspace write idempotent.** Build each path from a stable key of the source (a person's id, an order number), never from a count, the time or a random value, and compare before writing, so the next run finds what the last one saved and writes nothing twice.
- **Put the record of what the run did last.** A cursor or a "synced at" card in the automation's own workspace saves after every other workspace, so the cursor never moves ahead of the data the other workspaces hold.

### `realm.current.automation`

| Field            | Holds                                                                                                                        |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `url`            | the Automation card's URL                                                                                                    |
| `trigger`        | `{ label, kind }`; `kind` is `cron`, `once`, `webhook`, or `manual` for a Preview or a Run now, whose label is `manual`       |
| `scheduledAt`    | when the trigger came due, or when a person started the run (ISO 8601)                                                       |
| `lastSuccessAt`  | when the automation's last complete run started, or absent before the first; a Preview never counts                          |
| `params`         | the card's params, name to value                                                                                             |
| `webhookPayload` | the delivery's body, for a webhook run: its JSON, or its text when the body isn't JSON                                       |
| `dryRun`         | `true` for a Preview; check the flag before each outside call that changes something (_Outside calls in a Preview_)         |

Branch on the trigger's label when triggers share a script, and give a manual run a sensible default:

```js
const { trigger, params } = realm.current.automation;
const label = trigger.kind === "manual" ? "weekday-mornings" : trigger.label; // a Preview or Run now
if (label === "kickoff") {
  // the one-time first run: build the full report
} else {
  // the weekday run: only what changed since the last complete run
}
```

`realm.current.url` is the workspace's root URL.

A script never branches on `dryRun` to skip its writes: a Preview already saves nothing, and the person reads the Preview's writes to judge the script. A script branches on `dryRun` only around an outside call that changes something (_Outside calls in a Preview_, below).

## Calling an outside service

A run calls an outside service only through a `callApi` operation on a card type, invoked with `realm.operations.invoke(cardPath, operationName, payload)`:

```js
const { document } = await realm.operations.invoke(
  "GitHubRepository/boxel",
  "openIssues",
  { page: "1" },
);
const { status, headers, body } = document;
```

The call answers `{ path, operation, document }`, and `document` holds the service's response, whatever its status: a 404 or a 500 comes back as `{ status, headers, body }`, or as the object the operation's `output` maps it to. Check `status` before reading `body`. A call Boxel refuses throws, and nothing is sent.

1. **Declare the operation on a card type** ([`card-operations-authoring`](../../card-operations-authoring/SKILL.md), [`api-integrations`](../../api-integrations/SKILL.md) §3): a `label` saying what the person agrees to, the key in a header as `{{userKey}}`, and one operation per request. A run calls as the person who switched the automation on, so `{{userKey}}` takes that person's key.
2. **List the operation in the card's `operations`.**
3. **Each key's owner approves the automation's use of the key when the automation is switched on**, in Boxel's secure window ([`api-keys`](../../api-keys/SKILL.md)), never at the first run. When some missing approval is the payer's (the payer's own key, or a key the payer shares with the workspace), the payer approves every such call in one confirmation in that window once the automation is on, with **On a schedule only** chosen, after seeing what the approval covers and the code the window shows. A key another person shares with the workspace waits for that person's approval. An `{{apiKey}}` slot with no share waits for a direct writer of the workspace to share a key, and then for that key's owner to approve. Until every approval is in place, the automation is _waiting for key approval_ and runs nothing. An approval lasts while the automation makes the same calls for the same payer: an edit to `operations` or to a webhook trigger, a change of payer, or a raised limit stops the approval matching, and the automation waits until each key's owner approves again (an edit back to the approved version matches again). Lowering a limit or changing the schedule keeps the approvals. An edit to the script or the params keeps them too: the automation keeps running, and nobody is asked again. When several automations in a workspace wait on the user, follow [`api-keys`](../../api-keys/SKILL.md) (_Approving a workspace's waiting automations_): list them, explain the change in a few lines, quote the code, and open the secure window once for all of them. A resume by another direct writer makes that person the payer, whose own keys then need approving.

A run's own AI requests carry text only. To make an image, call the AI vendor through a `callApi` with the person's own key ([`api-integrations`](../../api-integrations/SKILL.md) → _Images from an AI vendor_).

## Outside calls in a Preview

**A Preview holds back the workspace writes and nothing else.** Every `callApi` operation and every `realm.resolve` request in a Preview goes out for real, exactly as in any other run, and costs the same credits. So a call that sends, creates, charges or deletes something at an outside service does that in a Preview too, and Boxel then throws away the workspace writes the call was based on.

Sort each outside call by what the call does at the service:

- **A read** lists, fetches or searches, and changes nothing at the service. Make every read in a Preview too: the rest of the script needs the answers, and the person judges the Preview by what a real run would write.
- **A change** sends a message or an email, creates, updates or deletes a record, places an order, or charges money. Make no change in a Preview.

### Check `dryRun` before each change

Read `realm.current.automation.dryRun` once, and put each change behind the check. In a Preview, log what the call would have sent instead, so the person reading the Preview sees what a real run sends: a `console` line holds the detail, and a task on the current milestone holds the count.

```js
const { dryRun } = realm.current.automation;
// … the reads and the workspace writes run in every kind of run …
let bought = 0;
for (const [path, order] of batch) {
  const payload = {
    idempotencyKey: `label-${order.orderId}`,
    orderId: order.orderId,
    address: order.address,
    weightGrams: String(order.weightGrams),
  };
  if (dryRun) {
    console.info(`Preview: would buy a label for order ${order.orderId}: ${JSON.stringify(payload)}`);
    continue;
  }
  const { document } = await realm.operations.invoke(carrier, "buyLabel", payload);
  if (document.status !== 200 && document.status !== 201) {
    console.warn(`order ${order.orderId}: the carrier answered ${document.status}`);
    continue;
  }
  bought++;
}
realm.progress.task(
  dryRun
    ? `Would buy ${batch.length} shipping labels (Preview)`
    : `Bought ${bought} of ${batch.length} shipping labels`,
);
```

An operation fills the person's key in at the realm server, so the payload a script logs holds no key. Log the values the call sends, never a response body.

### Send the data, never a link to it

An outside service sees only what the workspace has saved, and a run's writes wait for the end of the run. So a card the run created or changed reads, at the card's URL, as the version from before the run, or as a 404 for a new card. That holds in a Run now as much as in a Preview. Put every value the service needs into the request itself, as params the operation places in its `json` or `form` body, and never pass the service a workspace URL to fetch.

### Find what the run wrote by its key, never by search

`realm.cards.search` reads the index as the index stood when the run started, in every kind of run. A search misses each card the run created and matches each card the run changed on the card's old values. To read back what an earlier step of the run wrote, call `realm.cards.get` on the path built from the item's key (`Order/${order.id}`), which answers the run's own version, or keep the values in a `Map` in the script.

### Make each change last, and safe to repeat

Boxel saves a run's writes after the script ends, all or none, so a run can end without saving anything after the script made its outside calls. A later step throws, the run reaches one of its limits (`callApiCalls`, `writes`, `seconds`), or the save itself fails at the end, for example because the person the run acts as lost direct write to the workspace. The service then acted on writes the workspace never got, and the next run starts from the workspace without them.

- **Put each change after the workspace writes the change depends on.** Stage the card first and call the service second: Boxel checks each write as the script makes the write (`forbidden-path`, a path clash, the `writes` limit) and throws there, so a refused write stops the script before the service acts. Make the changes the script's last step where the script allows.
- **Send an idempotency key with each change**, so the service answers a repeat with its first result instead of acting twice. Build the key from the upstream item's own id (`label-${order.id}`), or, for work tied to one scheduled run, from the trigger's label and `realm.current.automation.scheduledAt`. Never build the key from a random value or the current time: the next run has to send the same key for the same item. Declare the key as a param of the operation and send it where the service reads it (an `Idempotency-Key` header, or a reference field in the body).
- **Bound the changes a run makes.** Take at most a batch of items a run (`MAX_LABELS`), sized so the batch's calls and writes fit the run's limits with room to spare, and leave the rest pending for the next run. A cursor on a time reads from its boundary inclusively, since two items can share the boundary's time; the card paths come from each item's key, so the item a run reads again costs nothing. A run that reaches a limit partway through its changes saves nothing, so the next run meets the same backlog, makes the same calls, and reaches the same limit.
- **Record each change on the item's card** (`labelId`, `postedAt`), so the next run skips what already happened. When the save failed, the next run finds the item pending, sends the change again with the same key, and the service answers with the first result.

A service that takes no idempotency key can act twice after a failed save. For such a service, look the item up at the service before each change where the service allows a lookup, and say in the reply to the person that a failed run can repeat the change.

## The workspace is the state

A run remembers nothing: each run starts from the workspace as the last run left it. So the workspace holds everything a later run needs, in cards and files the person can also read.

- **Derive each card's path from the item's own key.** One card per issue at `Issue/boxel-1234`, from the repository and the issue number, never `Issue/1`, `Issue/2` in the order a run found them. A later run then finds the same card for the same item, and a second run of the same slot writes the same files.
- **Compare before writing.** Read the card first (`realm.cards.get` in a `try`, since the card may not exist yet), and write only when a field the run owns changed. An unchanged card costs nothing, and the `writes` limit stays clear for real changes.
- **Write a status instead of deleting.** When an item disappears upstream, set `status: 'closed'` (or `stale`, `archived`) on its card. A run can't delete, and the person keeps the history. Mark an item gone only after the run read the service's whole list: a run that stopped paging early has not seen the rest, and would mark every item it missed.
- **Start from the last complete run.** `realm.current.automation.lastSuccessAt` says when the last complete run started, so ask the service only for what changed since then (`since=` on GitHub's issue list). A failed run doesn't move `lastSuccessAt`, so the next run covers the gap. Before the first complete run `lastSuccessAt` is absent. When a run acts on each item it finds (buys, sends, charges), start from a date the person confirms in the chat and the card holds as a param, never from the start of the service's history. On a card with a webhook trigger, every delivery's run moves `lastSuccessAt` too, so a catch-up run looks back over a fixed window instead (_Webhook triggers_).
- **Keep the run's own bookkeeping in a card or file**, such as a cursor or the last item seen, when the service pages by token rather than by time.
