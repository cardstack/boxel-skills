# Paging, Retries, Logging & Milestones (`realm.progress`)

## Paging and retrying

**Read a workspace a page at a time.** `realm.cards.search` answers `{ cards, total, truncated }`; ask for the next `page.number` until `truncated` is `false`. A search refuses a page whose cards together are too large, and the error names a page size that fits: ask again with that size. The catalog's `weekly-card-count` script shows both (worked examples, below).

**Read a service a page at a time** through an operation that takes the page as a param, never a URL from the response (an operation never takes a URL from the caller):

```ts
@operation static openIssues = {
  base: 'callApi',
  label: 'List a repository’s open issues, with your GitHub key',
  params: { page: StringField },
  url: 'https://api.github.com/repos/{owner}/{repo}/issues',
  path: { owner: instance('owner'), repo: instance('repo') },
  query: { state: 'open', per_page: '100', page: params('page') },
  headers: { accept: 'application/vnd.github+json', authorization: 'Bearer {{userKey}}' },
} satisfies OperationDeclaration;
```

```js
const issues = [];
for (let page = 1; page <= 10; page++) {
  const { document } = await realm.operations.invoke(repository, "openIssues", {
    page: String(page),
  });
  const { status, headers, body } = document;
  if (status !== 200)
    throw new Error(`GitHub answered ${status} for page ${page}`);
  issues.push(...body);
  if (!/rel="next"/.test(headers.link ?? "")) break;
}
realm.progress.task(`Fetched ${issues.length} open issues`); // one task for the loop, not one a page
```

Cap the loop (`page <= 10`) so a service that never stops paging can't spend the run's `callApiCalls`, and size `callApiCalls` for that cap.

**Retry a failed call a few times, then leave the work for the next run.** A script has no `setTimeout` and can't wait between attempts, so retry at once for a `5xx` or a network error, at most twice, and stop on a `4xx` (`429` included: the service asked for a pause the script can't take). When the retries fail, throw: the run ends without saving, and the next run starts from the same workspace. When part of the work can stand alone, save what succeeded, record what didn't in a status field, and let the next run pick up the rest.

## Logging, milestones and tasks

`console.log`, `console.info`, `console.warn` and `console.error` write to the run's log, which a direct writer reads for each run. Tasks (below) say on the card what the run did; the log holds the detail behind them for whoever debugs a run: which items were skipped and why, the service's status when it wasn't `200`, a retry. Boxel replaces keys and tokens with `[REDACTED]` in the log, but log no response bodies: one line can hold up to 10,000 characters, and a run's log keeps at most 10,000 lines.

Milestones show where a run got to. Declare every milestone up front with one `realm.progress.plan([...])` call of string literals, and mark each as the run reaches it:

```js
realm.progress.plan(["Fetch issues", "Sort issues", "Write digest"]);
realm.progress.milestone("Fetch issues");
// …
realm.progress.milestone("Sort issues");
```

The Automation card lists the plan's milestones before any run, and after a run shows how long each took and where a failed run stopped. Write the plan as one literal array at the top of the script, since the card reads the milestones from the script's text. Names are at most 80 characters, and a plan holds at most 50.

**Tasks say what the run did inside a milestone.** `realm.progress.task(text)` reports one notable task inside the current milestone. The Automation card lists each milestone's tasks under the milestone, live while the run runs, so a person sees what the run did, not just how far it got:

```js
realm.progress.milestone("Group by label");
// …
realm.progress.task(
  `Grouped ${issues.length} issues under ${labels.size} labels`,
);
realm.progress.task(`Skipped ${archived.length} archived issues`);
```

- **Report what a person would check.** One task per meaningful unit of work: a fetch from a service, a file written, a group of cards updated, a batch sent to the AI, items skipped and why. Never one per loop iteration over items: report once after the loop with the number. Ask "would the person reading this run want to see this line?"
- **Word a task as a short line in plain words, past tense and active voice, naming the thing the task acted on and the number when there is one**: "Fetched 42 open issues", "Wrote reports/open-issues.md", "Sorted 12 tickets by rule", "Skipped 3 archived issues". Never "Processing…", "Done", "Step 2", a bare count such as "40 of 120", a variable dump or a code identifier the person never sees.
- **Keep a task short: a task past 200 characters, or an empty one, throws.** A run saves all of its writes or none, so one long task throws the whole run's work away. A task that takes in a value of unknown length (a title, a path, a param, a list of labels) cuts the value short or reports a number instead: `Skipped ${skipped.length} issues`, not `Skipped ${skipped.join(", ")}`.
- **Report a few per milestone**: one to five is usual. A run records at most 200 tasks, and the card shows a milestone's latest five with a button for the rest, so ten tasks in one milestone are already hard to read.
- **A milestone needs no task when its name says it all**: a single step with one outcome, such as "Load settings" that reads one fixed file. A milestone whose outcome varies (how many items, which branch the script took, what it skipped) gets a task that says which, zero included: "Skipped 0 archived issues" tells the person the script checked and found none, where no line leaves them guessing. Never wrap such a task in `if (count > 0)`.
- **Mark the milestone first.** A task before the script's first milestone throws.

Progress, task and console calls return nothing, so the script needn't `await` them. A run reports at most 5,000 of them. `realm.progress.count` records nothing: a script that calls the method runs on, and the run's log says once to report tasks instead.

A script before and after it reports tasks:

```js
// Before: the card shows the milestones and a count, and says nothing of what the run did.
realm.progress.milestone("Fetch issues");
for (let page = 1; page <= 10; page++) {
  // …
  realm.progress.count(page, page);
}
realm.progress.milestone("Write digest");
await realm.fs.writeText("reports/open-issues.md", digest);
```

```js
// After: one task for the fetch with its numbers, one for what the fetch skipped, and one for the file the run wrote.
realm.progress.milestone("Fetch issues");
let pullRequests = 0;
for (let page = 1; page <= 10; page++) {
  // … GitHub lists pull requests as issues too; the loop counts them in pullRequests and keeps the rest in issues.
}
realm.progress.task(`Fetched ${issues.length} open issues`);
realm.progress.task(
  `Skipped ${pullRequests} pull requests GitHub listed as issues`,
);
realm.progress.milestone("Write digest");
await realm.fs.writeText("reports/open-issues.md", digest);
realm.progress.task("Wrote reports/open-issues.md");
```
