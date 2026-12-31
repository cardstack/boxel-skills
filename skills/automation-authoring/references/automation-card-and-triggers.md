# Automation Card Schema, Triggers & Caps

## The card

```json
{
  "data": {
    "type": "card",
    "attributes": {
      "cardInfo": {
        "name": "Weekday issue digest",
        "summary": "Every weekday at 8:30 AM in New York, lists the repository's open issues by label in reports/open-issues.md."
      },
      "triggers": [
        {
          "kind": "cron",
          "label": "weekday-mornings",
          "expression": "30 8 * * 1-5",
          "timeZone": "America/New_York",
          "untilDate": null,
          "untilTime": null,
          "count": null,
          "date": null,
          "time": null,
          "webhookPath": null
        }
      ],
      "operations": [
        {
          "targetType": {
            "module": "../github-repository",
            "name": "GitHubRepository"
          },
          "operation": "openIssues"
        }
      ],
      "caps": {
        "callApiCalls": 5,
        "responseBytes": 2000000,
        "resolveCalls": 0,
        "aiCredits": 0,
        "writes": 1,
        "seconds": 120,
        "dailyCredits": 20,
        "monthlyCredits": 200
      },
      "params": [
        { "name": "repository", "value": "GitHubRepository/boxel" },
        { "name": "reportPath", "value": "reports/open-issues.md" }
      ],
      "batchedAI": false
    },
    "relationships": {
      "script": { "links": { "self": "../scripts/weekly-digest.js" } }
    },
    "meta": {
      "adoptsFrom": {
        "module": "@cardstack/catalog/automation/automation",
        "name": "Automation"
      }
    }
  }
}
```

The card above lives at `automations/Automation/weekday-issue-digest.json`, so `../scripts/weekly-digest.js` is `automations/scripts/weekly-digest.js`, and the operation's `../github-repository` is the module `automations/github-repository.gts`. Relative links resolve against the card's own URL.

Boxel reads the card as data and never runs card code, so every value goes in a stored field. Search the workspace for an existing Automation card before writing one (`realm.cards.search` with `filter: { type: { module: '@cardstack/catalog/automation/automation', name: 'Automation' } }`), and extend that card when the request fits it.

### Triggers

Each trigger has a `kind`, a `label`, and the fields for its kind. Write every field of the trigger, `null` where the kind doesn't use it, as above.

| `kind`    | Fields                                                                                | Fires                                                   |
| --------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| `cron`    | `expression`, `timeZone`; optional `count`, and `untilDate` with optional `untilTime` | on the schedule, until `count` runs or past `untilDate` |
| `once`    | `date` (`YYYY-MM-DD`), `time` (`HH:MM`, 24-hour), `timeZone`                          | once, at that wall-clock time in that zone              |
| `webhook` | `webhookPath`: one of the workspace's incoming webhooks                               | on each signed delivery to that webhook                 |

- **A label names the trigger**, unique within the card, lowercase with hyphens (`weekday-mornings`, `kickoff`). Boxel counts each trigger's runs by label, so editing a trigger's schedule keeps the count, and a renamed label starts a new one. `manual` is reserved, since Boxel uses it for runs a person starts by hand.
- **A cron expression has five fields**: minute, hour, day of month, month, day of week. Lists (`1,15`), ranges (`1-5`), steps (`*/15`), names (`MON`, `JAN`) and the macros `@hourly`, `@daily`, `@weekly`, `@monthly` and `@yearly` work. Seconds, `?`, `L`, `W` and `#` don't. When both day fields are restricted, a day matches when either matches: `0 9 13 * FRI` is every Friday and every 13th.
- **A cron trigger fires at most once every 5 minutes.** Boxel refuses `* * * * *` and `*/2 * * * *` (`cron-too-frequent`).
- **`timeZone` is an IANA name** (`America/Chicago`, `Europe/Berlin`, `UTC`), never an offset like `-05:00`. A wall-clock schedule ("daily at 05:30") stays at 05:30 local time through daylight-saving changes.
- **`untilDate` includes its day.** Without `untilTime`, the trigger stops at 23:59 that day. With both `count` and `untilDate`, whichever comes first stops the trigger.
- **One card may hold several triggers**: weekday mornings plus a one-time kickoff, say. Each fires on its own, and the script reads which one fired (`realm.current.automation.trigger.label`).

#### Webhook triggers

A `webhook` trigger runs the script each time a service delivers an event to one of the workspace's incoming webhooks: a GitHub push, a new issue, a pull request review. The trigger's `webhookPath` names the webhook.

- **Pick the webhook; never make one up.** An incoming webhook's path is `whk_` and 32 hex characters, which Boxel generated when a direct writer of the workspace made the webhook. Only a webhook a direct writer made is one of the workspace's webhooks, and switching on refuses a trigger naming any other path, or one that doesn't exist. Write `webhookPath` as `null` and ask the person to pick the webhook in the Automation card's editor, which lists the workspace's webhooks, or ask the person for the path. Get the webhook picked before the first Preview: a card whose webhook trigger has no path doesn't read, so Boxel refuses a Preview or a Run now until the trigger names one.
- **The service must sign the way Boxel checks.** Boxel accepts a delivery whose body is signed with HMAC-SHA256 under the webhook's signing secret, in the header the webhook names: how GitHub signs (`X-Hub-Signature-256`). A service that signs another way, such as Stripe (`Stripe-Signature`, over a timestamp and the body) or Google Drive's push notifications (no signature), is refused at the door, and its deliveries start no run. So make a webhook trigger only for a service that signs the way GitHub does. For any other service, make no webhook trigger: write a cron trigger whose run reads from the service what changed since the last run, and tell the person Boxel can't take that service's deliveries, so the automation checks the service on a schedule instead.
- **The run reads the delivery** as `realm.current.automation.webhookPayload`: the body's JSON, or the body's text when the body isn't JSON. Check the fields the script needs before reading them, since a service sends many kinds of event to one webhook (GitHub names each kind in the `X-GitHub-Event` header, which the script doesn't see, so tell events apart by their fields).
- **A redelivery starts no second run.** A delivery the service sends again with the same id (GitHub's _Redeliver_, by hand or through GitHub's API) reaches the run the first delivery started. GitHub doesn't send a failed delivery again on its own.
- **Each delivery's run is charged to the payer**, like a scheduled run, and counts against the card's daily and monthly credit caps. A service that delivers often spends often: set `dailyCredits` to what a busy day may cost.
- **Switching on agrees to the webhook.** Pointing a switched-on automation's trigger at another webhook, or adding a webhook trigger, pauses the automation until a direct writer resumes the automation and agrees to the new webhook. Boxel also pauses the automation when a delivery arrives and the person who made the webhook is no longer a direct writer of the workspace.
- **A delivery can be missed.** GitHub gives up on a delivery Boxel didn't answer, and a delivery that arrives while the automation is paused starts no run, and Boxel runs no delivery twice: not one whose run was lost, and not one whose run Boxel refused because the payer's credits ran short or a credit cap was reached. So pair the webhook trigger with a cron trigger, nightly say, that reads from the service what changed over a fixed window and catches up on anything a delivery missed:

```json
"triggers": [
  {
    "kind": "webhook",
    "label": "issue-events",
    "webhookPath": null,
    "expression": null,
    "timeZone": null,
    "count": null,
    "untilDate": null,
    "untilTime": null,
    "date": null,
    "time": null
  },
  {
    "kind": "cron",
    "label": "nightly-catch-up",
    "expression": "0 2 * * *",
    "timeZone": "America/Chicago",
    "count": null,
    "untilDate": null,
    "untilTime": null,
    "date": null,
    "time": null,
    "webhookPath": null
  }
]
```

```js
// `listIssuesUpdatedSince` and `recordIssue` are the script's own functions.
const { trigger, webhookPayload, scheduledAt } = realm.current.automation;
let issues;
if (trigger.kind === 'webhook') {
  // One event: act on the issue it names, if it names one.
  if (!webhookPayload?.issue) {
    console.log('Skipped an event that names no issue');
    return;
  }
  issues = [webhookPayload.issue];
} else {
  // The nightly catch-up, or a Preview or Run now: every issue updated in
  // the two days before this run, read from GitHub.
  const since = new Date(Date.parse(scheduledAt) - 2 * 24 * 60 * 60 * 1000);
  issues = await listIssuesUpdatedSince(since.toISOString());
}
for (const issue of issues) {
  // One card per issue, at a path from the issue's own number, so the
  // catch-up and the webhook write the same card for the same issue.
  await recordIssue(issue);
}
```

The catch-up looks back over a fixed window, not from `lastSuccessAt`: every delivery's run that completes moves `lastSuccessAt`, so a catch-up starting there would skip a delivery missed before the latest one. The window is longer than the time between catch-ups, so a catch-up that failed one night is covered the next. The catch-up writes the same cards the webhook runs write, so it changes nothing for an issue a delivery already recorded.

The catch-up recovers only what its window covers. A pause longer than the window (the automation's webhook changed, a webhook's maker lost write, runs kept failing, or a person paused the automation) loses the events in between. So make the window cover the longest pause you expect, or keep a cursor in a workspace file that only the catch-up moves.

#### One-time runs

A `once` trigger runs the script one time. Write the request's time as a date and a wall-clock time in the user's zone:

- **"An hour from now", "in 20 minutes".** The conversation states the current date and time in UTC. Add the delay to that time, then convert the sum to the user's zone with the zone's UTC offset on that date (New York is UTC−5 in winter and UTC−4 in summer). Round up to the next whole minute. A `run-realm-code` script has no `Intl`, so do the conversion in the reply, not in the script, and write the result into the trigger. A sum that crosses midnight in the zone moves the date too. Before writing the trigger, check the result: the current time in the zone, plus the delay, is the trigger's time. A trigger at the current time means the delay was never added.
- **"Tonight at 9", "Friday morning".** Today's date in the user's zone, or the next such day, at the time named (`21:00`; ask what "morning" means when it matters).
- **A time already past** never fires. Check the date and time are ahead of now in the zone before writing them.

Tell the user the run's time in words and in the zone, with the weekday worked out from the date ("Wednesday, November 18, 2026 at 3:45 PM Eastern"), so a wrong date or zone shows before anything runs. Say the automation runs at that time once the automation is switched on (_Before anything runs_), and never that the run is scheduled until a switch-on answers `state` `active`: writing the card schedules nothing.

### Limits

`caps` holds the limits each run keeps to, and the credits the automation may spend in a day and a month. Every run limit is required. `0` forbids the thing: a run with `resolveCalls: 0` makes no AI request.

| Field            | Shown as        | What a run may do                                                                                  |
| ---------------- | --------------- | -------------------------------------------------------------------------------------------------- |
| `callApiCalls`   | Outside calls   | `callApi` operations, counted one per call                                                         |
| `responseBytes`  | Data received   | bytes read from outside services, all calls together (the card shows megabytes)                    |
| `resolveCalls`   | AI requests     | `realm.resolve` calls                                                                              |
| `aiCredits`      | AI spending     | credits the run's AI requests may cost, each counted at its most (a token for every byte of the request, and `maxTokens` of output, at the model's highest rates) until the cost is in |
| `writes`         | Saves           | files the run saves, card instances included                                                       |
| `seconds`        | Run time        | seconds the script may run, at most 1200; a wait for batched AI doesn't count                      |
| `dailyCredits`   | Credits a day   | credits the automation may spend in a day, counting runs, AI and storage; at most `monthlyCredits` |
| `monthlyCredits` | Credits a month | credits the automation may spend in a calendar month, counting runs, AI and storage                |

- **Write a first guess from what the script does, with room to spare**: two pages of issues at 100 a page is 2 calls, so `callApiCalls: 5`. A run that reaches a limit stops with an error and saves nothing. The guess is for the first Preview; set the limits from what that run measured (below) before switching the automation on.
- **Set `monthlyCredits`.** Switching an automation on asks the person to confirm the monthly cap, and a card without one can't be switched on.
- **Raising a limit on a switched-on automation pauses the automation** until a direct writer of the workspace switches it on again and confirms the new limits. Lowering a limit takes effect on the next run. So size the limits before the switch-on, not after the first scheduled run reaches one.

#### Measure, then set the limits

After the first Preview, set each limit from what the Preview measured, before asking to switch the automation on. `realm.automations.readRun(run)` answers the measures (a Run now's report reads the same):

- `cost.credits` and `cost.creditsByKind`: what the run was charged, together and by kind (`run`, `ai`, `run_indexing`);
- `cost.callApiCalls`, `cost.callApiResponseBytes`, `cost.resolveCalls`, `cost.writes` and `cost.aiCreditsSpent`: what the run used, against the matching limit;
- `timings.countedMs`: the time the run's `seconds` limit counted, each time the script ran, until the script ended. A wait for batched AI in between doesn't count, and neither does saving the run's changes;
- `timings.runMs`: how long the run took from its start to its finish, waits for batched AI included;
- the log lines: one line for each AI request, with its model and the tokens it read and wrote (_"… 3210 tokens in, 1480 out"_).

Then set:

- **`callApiCalls`, `responseBytes`, `resolveCalls` and `writes`**: the measured figure times about 1.5, more when the work grows from run to run (a backlog, a list that gets longer). A run whose limit is the measured figure exactly fails on the first run that does a little more.
- **`seconds`**: the measured `timings.countedMs` times about 1.5 without batched AI, in seconds. With batched AI, a run runs its script again after each batch, and sends a late batch's requests again at the normal price, all inside its one `seconds` limit, so add room for those (_Size the limits for the batch_, under _Batched AI_).
- **`maxTokens` on each `realm.resolve`**: the output tokens the measured answers used, plus a margin, rather than the most the model allows. A model that reasons counts its reasoning in its output tokens, so read the measured output tokens before lowering it. Every hold below grows with `maxTokens`, so this is the cheapest way to make the other limits smaller.
- **`aiCredits`**: what the run's requests can _hold_, not what they cost. Each request holds its worst case (a token for every byte it sends, and `maxTokens` of output, at the model's highest rates) until its cost is in, so a request that answered in far fewer tokens than its `maxTokens` holds many times what it was charged. Without batched AI, `aiCredits` covers the AI the run has spent plus the worst case of every request in flight together: up to 8 at once (_Choosing the model_). With batched AI, it covers the AI the run has spent before its largest batch plus twice the worst case of every request in that batch (_Size the limits for the batch_). A request past the limit is refused, and the refusal names the request's worst case, which gives the figure to size from.
- **`dailyCredits` and `monthlyCredits`**: what the automation can have spent and held at once when a run starts (below). Without batched AI, and with runs that never overlap, that is the measured `cost.credits` times the runs a day (or a month), with a margin. With batched AI it is much more (_Size the daily and monthly limits for the batches too_, under _Batched AI_).

Write the measured limits to the card, then read the estimate for the switch-on question (_Before anything runs_, step 3), so the estimate the person sees is priced from the limits the automation will run with.

A Preview is always charged at the normal price, and never batches, so it measures the normal price, the tokens and the counts, never how long a batch takes. To see a run batch, switch the automation on and wait for its trigger (_Batched AI_).

Where nothing can Preview (outside the Boxel app, as in Claude Code), the limits stay a first guess from what the script does. Size `aiCredits` and, with batched AI, the daily and monthly limits from worst cases as above, and tell the person the limits are sized from worst cases, and that a Preview from the AI assistant in Boxel measures the run before the switch-on.

#### What the daily and monthly limits count

Boxel checks the daily and monthly limits as each scheduled run, webhook run or batch follow-up starts: what the automation was charged this UTC day (or month), plus what its runs and batches hold, must be under the limit. A run admitted under the limit can take the day past it by at most what that run costs. Previews and Run nows are charged to the person who clicks, and count against neither limit.

A run refused at a limit is lost, not delayed. It ends with `errorReason` `daily-credit-cap-reached` or `monthly-credit-cap-reached`, and nothing runs it again: the next run is the trigger's next one. A batch follow-up refused this way ends its run too, without saving anything the run did, and its batch is paid for all the same.

- **A run that is running holds the most it can cost**: its `seconds` and `responseBytes` at their prices plus its `aiCredits`, which `realm.automations.estimate(path)` answers as the per-run figure. With batched AI the `aiCredits` part counts twice. While its run is running, a batch holds nothing more, since the run's own hold covers it.
- **A batch holds its reservation once its run stops running**, twice the worst case of the batch's requests, from then until Boxel bills the batch. The bill can come after the batch is answered and after its run finished, so a batch can hold across the next run even with a deadline shorter than the time between runs. Each unbilled batch holds its own reservation, and a follow-up's check counts its own batch too.

So a held credit and a spent credit count the same against the limits. An automation that spends a few hundred credits a run can still reach a limit of a few thousand while none of that is spent, and the run refused then starts nothing and spends nothing. The payer's own balance is checked the same way: it must hold the run's per-run figure on top of what the payer's other runs and batches hold.

### Params

`params` holds `{ name, value }` pairs of strings: the repository to read, the file to write, a threshold. The script reads them as `realm.current.automation.params` (an object of name to value). Params belong to the automation, not to a trigger: when two triggers need different behavior, branch on the trigger's label in the script. Put anything the user might change later in a param rather than in the script.

### Outside calls

`operations` lists each `callApi` operation a run may call, as the card type (`targetType`, a code ref) and the operation's name. Boxel refuses a run's call to any operation the list doesn't name (`operation-not-declared`), before sending anything. See _Calling an outside service_ below.

### Other workspaces the runs read or write

`realms` lists other workspaces the runs reach besides the automation's own, each as `{ "realm": "<workspace URL>", "access": "read" }` or `"access": "write"`. `read` is the default when `access` is absent:

```json
"realms": [
  { "realm": "https://app.boxel.ai/school/roster/", "access": "read" },
  { "realm": "https://app.boxel.ai/school/attendance/", "access": "write" }
]
```

Leave `realms` out, or empty, unless the job reads data another workspace keeps, such as a roster or a calendar that several workspaces depend on, or keeps data in step across workspaces. Give a workspace `write` only when the run saves cards or files there: a sync that copies the roster into each workspace that keeps its own records of the same people, or a migration that moves a card type's instances to another workspace.

- **`read` reads only.** A run reads a listed workspace's files and cards, and writes only to workspaces listed with `write` and to the automation's own workspace.
- **`write` saves the way the automation's own workspace does.** The run's writes there wait for the end, are refused for modules, `realm.json`, policy cards and Automation cards, and delete nothing (_The script_, below). The `writes` limit counts the files the run saves in every workspace together.
- **Every workspace saves together, or none does.** When the script finishes, Boxel checks that every workspace would take the run's files, and saves nothing anywhere when one wouldn't. Otherwise Boxel decides to save, and keeps saving until every workspace has the changes, the automation's own workspace last. A reader of two workspaces can see one updated before the other. When a workspace can't take the changes yet (the payer stopped administering the workspace, say), Boxel keeps that workspace's changes and saves them once the workspace can take them, which can be much later; removing the workspace from the list doesn't cancel them. Until then, `realm.automations.readRun` answers the run with `errorReason` `commit-pending`, and the automation's next run doesn't start.
- **The payer administers each listed workspace.** Boxel turns the automation on, or resumes it, only for a person who is a realm administrator of every workspace the list names, and refuses anyone else, naming the workspace (`realm-not-administered`). A Preview or a Run now is refused the same way when the person who clicks isn't a realm administrator of every listed workspace, so the person who tests the automation needs that standing too. If the payer later stops administering a listed workspace, Boxel stops the run's reads and writes there and pauses the automation (`realm-access-lost`); changes a run already decided to save there wait, kept, until the payer administers the workspace again. A realm administrator of every listed workspace resumes it, or someone removes the workspace from the list.
- **Adding a workspace, or changing a workspace from `read` to `write`, pauses a running automation** (`realms-changed`) until the payer resumes it, as raising a limit does. Removing one, or changing one to `read`, asks for nothing.
- **Archiving or deleting a listed workspace pauses the automation** (`read-realm-archived`, `read-realm-deleted`), and the pause names the workspace. Archiving a workspace stops every read there. After a realm administrator restores the workspace, or someone removes it from the list, a realm administrator of every listed workspace resumes the automation. A deleted workspace has to come off the list: a new workspace made later at the same address is one the payer never agreed to, so the automation doesn't read it.
- **The list never names** the automation's own workspace or the base and catalog workspaces, which every run reads already, or the same workspace twice.
- **Each listed workspace sees the automation.** A listed workspace's realm config lists the automation under _Automations in other workspaces that read this workspace_, with its state, its payer, and _Reads_ or _Reads and writes_.

### `batchedAI`

Leave `batchedAI` `false` unless the script's AI requests can wait, and the person agrees to have the run take longer, up to the deadline, to save on them (_Batched AI_, below). `true` has a run send its `realm.resolve` requests as batches; the script is the same either way. `batchDeadlineMinutes` (1 to 1440, 60 when absent) is how long a batch may take before Boxel sends its requests at the normal price. Turning `batchedAI` on after the automation is switched on pauses the automation until a direct writer of the workspace resumes it in the Automation card and confirms, as raising a limit does.
