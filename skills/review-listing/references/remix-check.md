# Remix check — can a person take it and change it

Part of [`review-listing`](../SKILL.md). Links are relative to this file.

_Take the listing the way a stranger would, with each action, and prove the copy works._

A listing has three actions, and each can fail on its own. The sources are `commands/listing-use.ts`, `listing-install.ts` and `listing-remix.ts` in `cardstack/boxel-catalog`; read them if anything here looks out of date.

| Action | How someone runs it | What it writes into the taker's workspace | Whose code runs afterwards |
|---|---|---|---|
| **Use** | The AI assistant or `run-command`. The listing page has no button for it. | One blank card for each card or app spec, plus copies of the examples, supporting cards and skills. No code. | The catalog's |
| **Install** | The AI assistant or `run-command`. No button either. | The module of each linked spec, each linked skill, and each example, supporting card and card they link to, re-pointed at the copied modules. | The taker's copy |
| **Remix** | The **Remix** button on the listing page, or the AI assistant. | Everything Install writes, then opens code mode on the first example's module and starts an AI Assistant room. | The taker's copy |

You report. You fix nothing in the listing unless asked. Every check ends **pass**, **fail** or **not run**, with evidence.

## 1. Set up

- **Listing:** it must be deployed in a catalog realm you can reach. A listing that exists only on an unmerged branch has nowhere to be taken from: every check from step 3 on is "not run", and the report says what would make them runnable.
- **Taker:** run as an account that is not the listing's author and can only read the catalog. The author's account can read private data an example links to, so it hides that failure. The CLI's active profile is shared by every session on the machine: ask before switching it.
- **Scratch workspaces:** create two, named so they are plainly disposable (`npx boxel realm create remix-check-use "Remix check: Use"`, and one for Remix). Use and Remix go into separate ones, so the files of one cannot mask a failure of the other.

## 2. Predict

Do step 2 of [`review-listing`](../SKILL.md) first and keep its list of what copies. Each fail there is a failure you should now see happen. One that does not happen, or a failure it did not predict, means that step is wrong or out of date: report it.

## 3. Use

In the Boxel AI assistant, ask to use the listing in the scratch workspace; [`catalog-listing`](../../catalog-listing/SKILL.md) declares the tool. From a terminal:

```sh
npx boxel run-command @cardstack/catalog/commands/listing-use/default --realm <scratch> \
  --input '{"realm":"<scratch>","listing":"<listing-url>"}'
```

Then check:

- **Something landed.** Use writes nothing at all for a listing with a component spec, so for that listing this step does not apply: go to step 4. With only field or skill parts it writes no blank card, just the copies. Anywhere else, nothing landing is a fail.
- **The blank card opens** in isolated and in edit, with no data at all. This is the first thing the taker sees, and a template that assumes a field is set shows an error card here and nowhere else.
- **It takes data.** Fill one field in edit, save and reload. The value is still there.
- **The copied examples open**, and every link in them resolves inside the scratch workspace or to a public card.

## 4. Remix

Press **Remix** in the app, into the second scratch workspace. This one needs the app: the command switches to code mode and opens a chat room, and the prerenderer that `run-command` uses can do neither. From a terminal with no browser, run `listing-install` with the same input as above. That covers what Remix writes, and the second check below is "not run".

- **No error** from the action: no error message, no failed request, nothing in the console.
- **It lands in the right place:** code mode open on the first example's module with the example in the preview; on the theme card's JSON for a theme listing; or on the first skill's card for a listing with only skills. In every case, an AI Assistant room opens, named "Remixing" and the listing's name.
- **What landed matches step 2:** list the files (`npx boxel file list --realm <scratch>`) and compare them with the modules, cards and linked files step 2 said would copy. Everything lands in one new folder, and a `.ts` module arrives as `.gts`. A file missing or extra is a finding.

## 5. Does the copy work, and is it theirs

In each scratch workspace:

- **Indexing:** climb the queue-drained and indexing-errors rungs of [`indexing-operations.md`](../../boxel-environment/references/indexing-operations.md) → *Verifying a change landed*. No finding is a pass; a finding names the module, instance or link that failed.
- **Rendering:** every copied instance in isolated, embedded, fitted and edit. No error card, no blank region. [`capture.md`](../../design-review/references/capture.md) says which tool captures which format.
- **Nothing reaches back** (Remix only): search the installed files for the catalog realm's URL and for `@cardstack/catalog/`. A hit in `adoptsFrom` or in an import means that part still runs the catalog's code. It works, but the taker cannot change it. Report it as "tied to the catalog" and name the file; it is not a fail.
- **An edit takes effect** (Remix only). This is the proof. Change one visible string in the installed module of the first example, wait for indexing, and open the example again. The change shows and nothing errors. If the example looks the same, it is not running the taker's copy. A theme or skill listing copies no module to edit, so change the copied card instead: one colour in the theme, or one line of the skill's instructions.
- **Twice:** run Remix again into the same workspace. It lands beside the first, and the first still works.

## 6. Report

Lead with the answer to the question asked: can a person take this and use it without errors. Then one row for each check, grouped by action.

| Action | Check | Result | Evidence |
|---|---|---|---|

- **No:** any fail. Say what the person would see, in the order they would hit it, and which file causes it.
- **Not proven:** no fail, but a check in steps 3 to 5 not run. Name each one and what it needs.
- **Yes:** every check in steps 3 to 5 passed.

End with what is left behind: both scratch workspaces, with their URLs, and the AI Assistant rooms. Each Remix opens a room and sends it a prompt, which uses the account's AI credits, so the two runs leave two rooms. Ask before removing anything; the user may want to look. `npx boxel realm remove <realm-url>` removes a workspace.
