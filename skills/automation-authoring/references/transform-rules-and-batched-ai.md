# Reshaping Data, Rules Before AI & Batched AI (`realm.resolve`)

## Reshaping data

Filter, group, sum, sort or pick fields across a list of more than a few dozen items the run holds (a service's response, a JSON file, the cards a search found) with `realm.transform(input, program, { params })`, not a JavaScript loop; picking a field from a handful of items is a plain `map` in the script. Transform a whole array in one call, never one call per item. The program is BXL, jq with the Excel functions, and runs in a worker beside the script at full JavaScript speed, while the script's own loops run in an interpreter many times slower. Both spend the run's `seconds`: a program's time counts toward the run's time limit. Before the first program, read the `realm.transform` section of [`source-code-editing`](../../source-code-editing/SKILL.md): it has the spelling, what a program may not do, and the limits on each call.

```js
realm.progress.plan(["Total paid orders"]);
realm.progress.milestone("Total paid orders");
const { document } = await realm.operations.invoke(
  "Store/main",
  "recentOrders",
  {
    since: realm.current.automation.lastSuccessAt ?? "1970-01-01T00:00:00Z",
  },
);
if (document.status !== 200)
  throw new Error(`The store answered ${document.status}`);
const byProduct = await realm.transform(
  document.body.orders,
  'map(select(.status == params("status"))) | [.[].lines[]] | group_by(.sku) | map({sku: .[0].sku, units: map(.qty) | add}) | sort_by(-.units)',
  { params: { status: "paid" } },
);
realm.progress.task(
  `Totaled ${byProduct.length} products from ${document.body.orders.length} orders`,
);
```

- **Pass the array itself** (`document.body.orders`), not the response around it. A program that fails on its input says the input's top-level shape, so fix the program from the error.
- **Collect a paged service's items, then transform them once** the run has every page. When the pages together pass 1,000,000 bytes, transform each page as it arrives and combine the pages' results with one more transform, such as `add | group_by(.sku) | map({sku: .[0].sku, units: map(.units) | add}) | sort_by(-.units)` over the array of per-page results. A run makes as many calls as its `seconds` allow; the 100-call limit of a `run-realm-code` call doesn't apply. At most 8 calls may wait at once, and a call past that throws, so `await` each call rather than starting many with `Promise.all`: the programs run one at a time anyway. Each call takes at most 1,000,000 bytes in and returns at most 1,000,000 bytes, a run's calls move at most 10,000,000 bytes in and out together, and each program runs for at most 10 seconds.
- **A failed program throws in the script**, as any call does: one stopped at its 10 seconds included. Catch it only when the run can do without that result, and log why with `console.warn`; otherwise let the run fail, so it saves nothing and the next run tries again.

The run's log gets one line for its transforms, as the run ends: how many calls the script made, how many failed, and how long the programs ran. Report what the transforms produced with `realm.progress.task`, as above, not each call.

## Rules before AI

Settle every case a rule can settle in the script, and send only the cases left over to `realm.resolve`. A per-item test, such as a label check or a pattern on a title, is plain JavaScript, as below; reshaping a long list before or after it is a `realm.transform` (_Reshaping data_, above). A rule costs nothing and gives the same answer every run; an AI request costs credits and counts against `resolveCalls` and `aiCredits`.

```js
const unclear = [];
for (const issue of issues) {
  if (issue.labels.some((l) => l.name === "bug")) {
    triage.set(issue.number, "bug");
  } else if (/^docs?:/i.test(issue.title)) {
    triage.set(issue.number, "docs");
  } else {
    unclear.push({
      number: issue.number,
      title: issue.title,
      body: issue.body?.slice(0, 500),
    });
  }
}
if (unclear.length) {
  const { output } = await realm.resolve({
    instruction:
      "Sort each issue into bug, feature or question, from its title and body.",
    input: { issues: unclear },
    outputSchema: {
      type: "object",
      properties: {
        issues: {
          type: "array",
          items: {
            type: "object",
            properties: {
              number: { type: "number" },
              kind: { type: "string", enum: ["bug", "feature", "question"] },
            },
            required: ["number", "kind"],
            additionalProperties: false,
          },
        },
      },
      required: ["issues"],
      additionalProperties: false,
    },
  });
  for (const { number, kind } of output.issues) {
    triage.set(number, kind);
  }
}
```

- **One request for the whole set of items**, never one per item: each call counts against `resolveCalls`.
- **`realm.resolve({ instruction, input, outputSchema, maxTokens })`** answers `{ output, model }`, with `output` matching `outputSchema`. The schema is an `object` whose objects list every property in `required` and set `additionalProperties: false`. `instruction` is at most 2,000 characters, and `input` at most 128 KiB, so trim long text before sending it. `maxTokens` bounds the answer: 2,048 when absent, at most 4,096. Size each batch so both fit, about 100 short items a request, and send a larger set as several requests, each counted against `resolveCalls`. Work that needs more than these limits, or a model that reasons, names a model (_Choosing the model_, below).
- **No `webSearch` in a run.** Boxel refuses a run's AI request that searches the web, since Boxel can't price the request before sending it.
- **Set `resolveCalls` and `aiCredits` for the requests the script makes**: one or two a run for a combined request like the one above, one per item for work that has to go item by item (_Choosing the model_, below), and enough credits for the input the run sends. A script with no `realm.resolve` sets both to `0`.

### Choosing the model

A request that names no model asks a small, fast model, which suits sorting and repairing data. Analysis that needs a model that reasons, a long prompt, or a long answer names one with the `model` option. These options work only in an automation run, a Preview included: a script run by hand through `run-realm-code` is refused when it names one. The request is still a `realm.resolve`: billed to the run as AI credits, counted against `resolveCalls` and `aiCredits`, and written the same way whether batched AI is on or off.

```js
const { output } = await realm.resolve({
  model: "anthropic/claude-haiku-5.5",
  reasoning: { effort: "high" },
  system: analysisGuide, // long text every request in the run shares
  instruction: "Analyse the forecast for this resort.",
  input: { resort, conditions },
  outputSchema: forecastSchema,
  schemaInPrompt: true,
  maxTokens: 64000,
});
if (!isValidForecast(output)) {
  throw new Error(`The analysis of ${resort.name} doesn't match its schema`);
}
```

| Option | What it does |
| --- | --- |
| `model` | An OpenRouter model id from the models the AI assistant offers, or the default model, `openai/gpt-4.1-mini`, by name. Boxel refuses any other before sending, and the refusal lists the models it takes. |
| `reasoning` | `{ effort: 'low' \| 'medium' \| 'high' }` for a model that reasons. The reasoning is left out of the answer, but its tokens count toward `maxTokens` and are billed as output, so leave room for them: a high effort can think for tens of thousands of tokens. |
| `system` | Long guidance sent before the request: up to 1,000,000 characters with a named model, 32,000 without. Requests in a run that share the same `system` share a prefix the provider caches, so a request sent after the cache is written pays less to read it. Keep the text the same, byte for byte, across the run's requests. |
| `schemaInPrompt` | `true` writes `outputSchema` into the prompt rather than enforcing it strictly. Use it for a schema too large or too rich for strict output (any JSON Schema, up to 256 KiB). Boxel takes the JSON object out of the answer, and the script checks it against the schema. |

- **Larger limits with a named model.** A request that names a model takes an `instruction` of up to 64,000 characters, up to 2 MiB of `input` and `error` (the error a script passes as evidence for a repair), and a `maxTokens` of up to 256,000. Naming the default model gets these limits too. The model's own limits still apply: its context window holds the whole request plus `maxTokens`, and `maxTokens` can't pass what the model writes in one answer. A request past either is refused before the model runs. It costs no credits but counts against `resolveCalls`, and its error names the limit and the fix, for example _"the request doesn't fit anthropic/claude-haiku-5.5's context window of 200,000 tokens … Send less (split the input across several requests), lower maxTokens, or name a model with a larger context window"_.
- **A request past the default model's limits says how to fix it.** Its error names the limit and how much more a request that names a model takes. Name a model, rather than trimming input the work needs.
- **`aiCredits` counts each request at its most** until its cost is in: a token for every byte of the request, `system` text included, and `maxTokens` of output, at the model's highest rates (for input, the higher of its prompt and cache-write rates). The prompt cache lowers what a request is billed, never what it holds against `aiCredits`. A large `maxTokens` on a strong model holds many credits per request, and requests in flight together hold theirs at once, so size `aiCredits` for the requests a run sends together, not only for what they usually cost.
- **Requests in flight together.** Start the requests together with `Promise.all`. With a shared `system`, send one request first and the rest together after it answers: requests that start together each write the cache rather than read it. A run sends up to 8 at once, as many as Boxel lets one person have in flight; the rest wait for a slot. Each may take up to 10 minutes, and all of them share the run's `seconds`, at most 1,200. A run of many slow requests sends fewer, splits the work across runs, or turns on batched AI.

## Batched AI

With `batchedAI` on, a run sends its `realm.resolve` requests together as a batch, at about half the price, to be answered any time before the card's `batchDeadlineMinutes`. The script doesn't change: it calls `realm.resolve` and uses the answer, the same with batching on or off. Write it for `realm.resolve`, test it with a Preview, and turn batching on when the requests can wait.

**How a run waits.** The run goes until its script waits on nothing but `realm.resolve` answers. Boxel sends every request it waits on as one batch, stops the script, and the run waits, holding no workspace changes yet. Once the batch is answered, or its deadline passes, Boxel runs the script again from the start and hands it, call by call, what each call got the first time, without sending anything again: the files it read, the cards it found, the operations it ran, and now the AI answers. So the script picks up where it stopped, and its log shows each line once. It's one run on the Automation card, with the wait shown in the milestone the script was in. The run saves its changes once, when the script finishes.

**Opt in only for requests that can wait**: a nightly categorization, a weekly summary, a backlog worked through over days. Leave it off for an automation a person expects to see results from soon after its scheduled time. A batch that isn't answered by its deadline is still paid for, and Boxel sends its requests again at the normal price, so batching saves money only when batches usually beat their deadline. Set the deadline to **an hour or more**, and shorter than the time between the automation's scheduled runs, since the next scheduled run can start while one waits.

```js
realm.progress.plan(["Find untagged tickets", "Categorize tickets", "Save the cursor"]);
realm.progress.milestone("Find untagged tickets");
const { since } = (await realm.fs.exists("state/cursor.json"))
  ? JSON.parse(await realm.fs.readText("state/cursor.json"))
  : { since: null }; // the first run reads every ticket
// The run reads tickets up to the time its trigger came due, which is the
// same each time Boxel runs the script again, where the clock isn't.
const readUpTo = realm.current.automation.scheduledAt;
// … rules settle what rules can, leaving `unclear` …
realm.progress.milestone("Categorize tickets");
const chunks = [];
for (let i = 0; i < unclear.length; i += 100) {
  chunks.push(unclear.slice(i, i + 100)); // about 100 short tickets a request
}
// All the requests at once, so they go in one batch.
const answers = await Promise.allSettled(
  chunks.map((chunk) =>
    realm.resolve({
      instruction: "Categorize each ticket as billing, bug, or question.",
      input: { tickets: chunk },
      outputSchema: CATEGORIES_SCHEMA,
    }),
  ),
);
let saved = 0;
let failed = 0;
for (const [i, answer] of answers.entries()) {
  if (answer.status === "rejected") {
    failed += 1; // its tickets stay untagged
    continue;
  }
  // The script's own function: writes each ticket's category to its card
  // and answers how many it wrote.
  saved += await saveCategories(chunks[i], answer.value.output);
}
realm.progress.task(`Saved categories for ${saved} tickets`);
realm.progress.milestone("Save the cursor");
if (failed === 0) {
  await realm.fs.writeText("state/cursor.json", JSON.stringify({ since: readUpTo }));
} else {
  // The cursor stays, so the next run reads the untagged tickets again.
  realm.progress.task(`Left the cursor for ${failed} requests that got no answer`);
}
```

- **Ask for answers together.** A batch holds every request the script waits on at that moment, so start the requests together (`Promise.all` or `Promise.allSettled` over the list) rather than awaiting each in a loop. A loop that awaits one request at a time sends one request per batch and waits for each. A run sends at most 5 batches; past that, its requests go at the normal price.
- **The script must make the same calls when it runs again.** Build each request, file path and outside call from what the workspace and `realm.current.automation` hold (take a time from `scheduledAt`), never from `Math.random()` or the clock. The clock reads the run's start plus the time Boxel has spent running the script again, so the date repeats but `Date.now()` and `new Date()` don't: a call built from them is a new call. A script that makes different calls the second time fails the run, and the workspace keeps none of the run's changes, but a call the first time didn't make goes out before the run fails, so an outside call that changes something still needs its idempotency key (_Outside calls in a Preview_). A script edited while a run waits ends that run without its changes; the next run uses the edit.
- **An answer that fails** is that `realm.resolve` call's error, as it is without batching: catch it, leave its items as they were, and leave the cursor where it was so the next run reads them again.
- **Late answers.** A batch that wasn't answered by its deadline, or that failed, expired or was canceled, or whose answers Boxel can't read, has its requests sent again at the normal price when the run goes on. The script needn't tell: Boxel reports in the run whether the batch completed or its requests were sent at the normal price.
- **Pausing** the automation, or its waiting for a key approval, holds a waiting run; a run that is going on after its batch finishes first. Resume lets it go on, acting as and charged to whoever resumed. Removing the automation cancels it; the batch is paid for either way.
- **Size the limits for the batch.** Each request counts against `resolveCalls` once. A batch holds twice its requests' worst case against `aiCredits` until it is answered, so a missed deadline can't overspend: set `aiCredits` to at least the AI the run spends before its largest batch, plus twice what that batch's requests can cost at the normal price. A batch that would pass `aiCredits` isn't sent, and the run's requests go at the normal price from then on, saying so only in the run's log, so a card sized for the normal price never batches. The times the script runs share the run's one `seconds` limit, each running the script from the start again, and a late batch's requests are sent again at the normal price inside it before the script runs, so leave `seconds` room for the script to run a few times and for those requests.
- **Size the daily and monthly limits for the batches too.** They count each unbilled batch's reservation, and a running run's `aiCredits` twice (_What the daily and monthly limits count_). So a batched automation needs higher daily and monthly limits than the same automation without batching, though it spends about half. A run's AI sits in one place at a time: held by the running run, held by its unbilled batch, or billed (and a bill is at most the reservation). So size `dailyCredits` for one run's per-run figure, plus the batch reservation of every other run of the day, plus a margin for each run's time and data. Size `monthlyCredits` for the month's measured spend plus the same holds. For example, an automation that runs four times a day (every six hours) sends one batch of 10 requests whose worst cases add up to 950 credits. Each batch reserves 1,900, so `aiCredits` is 2,000, and the estimate's per-run figure is about 4,100: the `aiCredits` counted twice, plus the run's time and data. Then `dailyCredits` is about 4,100 + 3 × 1,900 = 9,800, so 10,500 with the margin. Without batching, the same automation, measured at 450 credits a run, needs about 4 × 450 × 1.5 = 2,700. Set at 3,000 with batching on, two unbilled batches hold 3,800, and the third run of the day is refused and lost, with nothing spent. Lowering `maxTokens` to what the answers use shrinks every one of those figures.
- **One model per batch.** The options in _Choosing the model_ batch like any request, and the script doesn't change. A batch goes to one model, so requests waiting together that name different models go at the normal price, and the run goes on batching the requests it waits on next.
- **A Preview never batches.** It sends each `realm.resolve` at once, at the normal price, charged to the person who clicked, in one pass, so it shows what the run would save without waiting. Keep a Preview's AI requests small: they cost the normal price. Don't branch on `dryRun` around `realm.resolve`.
- **A Run now batches only while the automation is switched on and active.** Batched AI is the payer's choice at switch-on, so a Run now of an automation switched on with `batchedAI` on batches as a scheduled run does, and its changes land only once its batch is answered, up to the deadline. A Run now before the switch-on, or while the automation is paused or waits for a key approval, sends each `realm.resolve` at the normal price, as a Preview does. To see a run batch, switch the automation on, then Run now or wait for its trigger. Don't offer a Run now of a switched-on automation with batched AI on to a person who wants the work done now; a Preview shows the result at once.
- **A run Boxel didn't let batch says why.** When the card has `batchedAI` on and Boxel doesn't let the run batch, the run's log has a line saying why, and `realm.automations.readRun(run)` answers `unbatchedAI`, `{ reason, message }`: `not-switched-on` (a Run now before the switch-on), `switched-on-without-batched-ai` (the automation was switched on, or last resumed, before the card turned `batchedAI` on; a direct writer resumes it in the Automation card), `automation-not-active` (a Run now while the automation is paused or waits for a key approval), `no-batches-left` (the run sent 5 batches), or `preview`. A run that may batch can still send some requests at the normal price: requests waiting together that name different models, a batch Boxel refuses when the run sends it (such as one past `aiCredits`), and a late batch's requests. Each of those has a log line of its own and no `unbatchedAI`, so read the log lines too before saying a run's requests were batched.
