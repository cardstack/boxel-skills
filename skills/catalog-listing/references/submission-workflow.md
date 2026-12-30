# Catalog Submission Workflow

Use this when a user asks to submit a catalog listing, make a PR for a listing, retry a failed submission, or inspect a `SubmissionWorkflowCard`.

## Mental Model

Catalog submission is a workflow, not an install/copy operation. The high-level action creates a `SubmissionWorkflowCard`, opens it for the user, and triggers the submission bot. The bot snapshots the listing files, creates a `PrCard`, commits the files to `cardstack/boxel-catalog`, opens a GitHub PR, and the workflow card tracks CI, review, and merge state.

## Entry Point

Preferred entry point:

- UI menu item on a catalog `Listing`: `Make a PR`
- Host command: `@cardstack/boxel-host/tools/create-and-open-submission-workflow-card`

Required input:

```ts
{
  realm: listingRealmUrl,
  listingId: listing.id,
  listingName: listing.name, // optional but strongly preferred
}
```

Use the high-level command. Do not create workflow cards by hand unless debugging, and do not bypass it by manually copying files into the catalog repo.

## Preconditions

Before starting the workflow:

- Listing card exists in a writable realm.
- Listing relationships are current: `specs`, `examples`, and `skills` point at the intended cards.
- Any generated specs have been refreshed with `listing-update-specs` if relevant.
- Source cards render and lint cleanly in their source realm.
- Listing examples are representative and safe to publish.
- No submitted content depends on private realms, local-only URLs, or unresolved cross-realm references.
- The host can find both catalog realms: one ending in `/catalog/` and one ending in `/submissions/`.
- The submission bot is configured and can be invited to the workflow Matrix room.

[`review-listing`](../../review-listing/SKILL.md) checks the listing's side of these, with evidence for each.

## What The Command Creates

`CreateSubmissionWorkflowCommand` does this:

1. Waits for Matrix readiness.
2. Loads the listing to recover `listingName` and `summary`.
3. Creates a Matrix room named `PR: <listingName>`.
4. Invites the submission bot.
5. Computes one branch name with `toBranchName(listingName)` and stores it on the workflow card so retries reuse the same branch.
6. Creates a `SubmissionWorkflowCard` in the listing realm with:
   - `title: Submit <listingName>`
   - `submittedBy`
   - `catalogRealmUrl`
   - `roomId`
   - `branchName`
   - `listing` relationship
   - `prCard` relationship initially null
7. Opens the workflow card in interact mode.
8. Sends a bot trigger event:
   - type: `pr-listing-create`
   - input: `roomId`, `realm`, `listingId`, `workflowCardUrl`, `workflowCardRealm`, `branchName`, optional listing metadata.

## Bot Workflow

The bot runner handles `pr-listing-create` and `pr-listing-retry`.

Fresh submission:

1. `collect-files` — runs `@cardstack/catalog/commands/collect-submission-files/default`.
2. `lint` — lints every lintable file and applies automatic fixes. Any error left stops the submission: it records `lintStatus: failed` and `lintErrors`. Lint the source before submission, so errors show up early.
3. `create-pr-card` — creates a `PrCard` in the `/submissions/` realm as the submission bot.
4. Links `SubmissionWorkflowCard.prCard` to the created `PrCard`.
5. Creates/reuses a GitHub branch from the stored branch name.
6. Commits the collected files under the branch/folder path.
7. Opens a GitHub PR against `cardstack/boxel-catalog`.
8. Clears `prCreationError` and `failedStep` on success.

`collect-submission-files` uses the same planning primitives as catalog install:

- `PlanBuilder`
- `planModuleInstall`
- `planInstanceInstall`

It includes listing specs, module files, spec instances, expanded examples, and linked skills. It rewrites source realm absolute URLs to relative repo paths so the submitted package is self-contained after merge. Binary files are separated from text files so they bypass `PrCard` size limits and are committed directly.

## Workflow Card State

`SubmissionWorkflowCard` presents five user-facing steps:

1. Choose a Listing
2. Create PR
3. CI Checks
4. Reviewer Approve
5. Merge into Catalog

It stores and displays:

- `listing`
- `prCard`
- `roomId`
- `branchName`
- `catalogRealmUrl`
- `lintStatus`
- `lintErrors`
- `lintFixedCount`
- `lintWarnings`
- `lintWarningCount`
- `prCreationError`
- `failedStep`

It queries GitHub event cards for pull request, check run, check suite, and review events, then computes CI/review/merge status from those events plus the linked `PrCard`.

`lintWarnings` holds the definition warnings from the `lint` step: places where a card or field definition uses a form that the Node indexer can't read. They appear on the **Create PR** step, whether lint passed or failed. Each entry has `file`, `line`, `message` and `referenceUrl`, a link to the rule's entry in the card definition syntax reference.

- **Warnings never stop a submission.** Only `lintErrors` make lint fail. Most cards that use a definition with a warning still work, but take longer to index. A few forms fail in the browser too: read the rule's entry at `referenceUrl` before you say that a card works.
- The card saves at most the first 50 warnings. `lintWarningCount` is how many there were.
- `line` is the line in the file as lint fixed and formatted it, so the same code can be on another line in the source realm. The pull request gets that version only when lint passes. When lint failed, nothing shows it, so find the form that the message describes.
- **Retry** clears `lintErrors` and the warnings and sets `lintStatus` to `pending` before it collects the files, and the lint step then records its own. If `failedStep` is `collect-files`, lint didn't run, so there is nothing to report from it. If `prCreationError` starts with `PR retry failed:`, the retry stopped before it cleared anything, and the rest of the card is from the earlier run.
- A card with no warnings isn't proof that there are none: lint reports these forms only from stage 2 of the indexing rollout. The `card-definition-syntax` skill lists the forms and what lint can miss. The card never reports what takes another realm module to see, such as `with-key-mismatch` for a helper imported from one or `non-realm-definition` for a class that builds on a package's: run `_lint` on the module for that.

## Failure Handling

Workflow failures are recorded on the workflow card:

- `failedStep`: one of `collect-files`, `lint`, `create-pr-card`, `github-pr`
- `prCreationError`: readable error message

If a submission fails, inspect the workflow card and the bot/GitHub event cards first. When lint failed, read each entry in `lintErrors` (`lintWarnings` didn't cause the failure):

- `[lint-source/out-of-memory]`, `[lint-source/failed]`, or a message that starts with `lint-source job failed for`: lint itself failed, and the entry says nothing about the code. Retry without changes. If it fails the same way again, report it as a lint problem.
- `[lint-source/too-large]`: the file is over the 300 KB lint limit. Split it. Linting the source beforehand only warns about this.
- Any other entry is an error in the code. Fix it.

Then use **Retry** on the card, which runs the `@cardstack/boxel-host/tools/retry-submission-workflow` host command with `{ workflowCardId }`. It reruns the workflow in the same Matrix room, so it needs a card with a `roomId` and a linked listing.

## Agent Rules

- Use the workflow command for submission. Do not synthesize PR branches or copy catalog files manually.
- Treat the workflow card as the canonical state object. Report its URL, current step, `failedStep`, `prCreationError`, and PR URL if linked.
- Run source lint and preview before submission because any lint error the bot can't fix stops the submission.
- Report `lintWarnings` as advice, apart from errors. Never call a submission failed or blocked because of them.
- If submission fails before the workflow card is created, inspect Matrix room cleanup errors and rerun from the listing. If the workflow card exists, inspect it first so room, branch, and PR card identity are not accidentally duplicated.

## Source Pointers

- Listing menu: [`catalog-app/listing/listing.gts`](https://github.com/cardstack/boxel-catalog/blob/main/catalog-app/listing/listing.gts) in cardstack/boxel-catalog
- Workflow command: `packages/host/app/tools/create-submission-workflow.ts`
- Open wrapper: `packages/host/app/tools/create-and-open-submission-workflow-card.ts`
- Retry command: `packages/host/app/tools/retry-submission-workflow.ts`
- Workflow card: [`submission-workflow-card/submission-workflow-card.gts`](https://github.com/cardstack/boxel-catalog/blob/main/submission-workflow-card/submission-workflow-card.gts) in cardstack/boxel-catalog
- File collection: [`commands/collect-submission-files.ts`](https://github.com/cardstack/boxel-catalog/blob/main/commands/collect-submission-files.ts) in cardstack/boxel-catalog
- Bot workflow: `packages/bot-runner/lib/pr-listing/pr-listing-workflow-handler.ts`
- GitHub PR writer: `packages/bot-runner/lib/pr-listing/create-listing-pr-handler.ts`
