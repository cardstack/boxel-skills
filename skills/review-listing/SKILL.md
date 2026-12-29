---
name: review-listing
description: 'Use when asked whether a catalog listing is complete or ready to list: "review the listing", "review this listing PR", "is it ready to list", "what is this listing missing", "is it standalone", "can someone remix this", "does Use work", "does it install cleanly", "check the example tiles", or whether something in the catalog can go: "is it safe to remove this", "what depends on this command", "can I move this file". Checks that the listing shows well in the catalog, that it arrives whole and working when someone takes it with Use, Install or Remix, and that a person or an agent can tell how to use it. Returns a verdict with evidence for each check and changes nothing.'
boxel:
  kind: skill
---

# Review Listing

_Whether a catalog listing is complete, for the three readers it has._

A listing is complete when three readers are served:

- **The browser** finds it in the catalog and knows from the tile and the page what they would get.
- **The taker** uses, installs or remixes it and gets something that works, with nothing left behind in the catalog.
- **The agent** finds its specs in a search and can use the code from the description alone.

You review. You change nothing and post nothing unless asked. Every check ends as **pass**, **fail** or **not run**, with the evidence beside it. A check you could not run is "not run", never "pass".

## Pair with

- **[`catalog-listing`](../catalog-listing/SKILL.md)** runs Use, Install and Remix, and its [`listing-summary.md`](../catalog-listing/references/listing-summary.md) holds the rules for the name and summary.
- **[`design-review`](../design-review/SKILL.md)** judges how the cards look. This skill asks only whether the listing is whole.

## References

- [`references/remix-check.md`](references/remix-check.md): take the listing with Use and Remix into scratch workspaces and prove the copy works and can be changed. Load it for step 7, or alone when the question is only "can someone remix this".
- [`references/example-tiles.md`](references/example-tiles.md): capture each example as a fitted tile and find the incomplete ones. Load it for step 6, or alone when the question is only about the example tiles.
- [`references/removal-check.md`](references/removal-check.md): find every card, skill, listing, spec and import that depends on something before it is removed, moved or renamed. Load it for step 8, or alone when the question is only "is it safe to remove this".

## 1. Resolve what to review

- **Listing path or folder:** read it from a checkout of `cardstack/boxel-catalog`, without changing that checkout.
- **Pull request or branch:** `gh pr diff <n> --repo cardstack/boxel-catalog --name-only`, keep the `*Listing/*.json` files, and check the branch out in a throwaway worktree (`git worktree add --detach`). Never switch the user's checkout.
- **A listing still in a workspace:** run every step against the workspace's own files. Step 8 waits for the submission's pull request.
- **Every listing:** say the count first, and run only step 2 unless asked for more.

What a listing has to carry depends on its kind. Use this row wherever a step below asks for specs or examples, and mark a step that has nothing to look at "does not apply", which is not a fail:

| Kind | Must link | Examples |
|---|---|---|
| **Skill** | At least one skill | None needed |
| **Theme** | The theme card itself, as an example | One is enough |
| **App, card, component, field** | At least one spec of that type | At least two |

## 2. Work out what installs

Read the files; nothing has to run. Install copies four things and nothing else: **the module of each linked spec**, **each example and supporting card with every card and file they link to**, **the modules those cards are made from**, and **each linked skill's card**. Modules from the base realm (`https://cardstack.com/base/…`, `@cardstack/base/…`) are never copied, because every workspace already has them: leave them off the list and out of the import check. A theme listing often copies no module at all, only its theme card. It points the copied cards at the copied modules, so a card whose `adoptsFrom` names the catalog is fine. It does not follow a module's imports or change them. The source is `commands/listing-install.ts` in the catalog and `packages/runtime-common/catalog.ts` in the boxel monorepo; read them if anything here looks out of date.

First write the list of modules that copy. Then check each of these. The first group are fails:

- **Links land.** Every spec, example, supporting card, skill, image, category and tag the listing links to exists, and so does every card the examples link to in turn. A link into another realm (`@cardstack/openrouter/…`) is not a missing catalog file; check it there, or mark it not run.
- **Specs point at something real.** Open the module in `ref.module` and find the export in `ref.name`. `export * from` does not settle it: open the file it names, and remember that it never passes on a default export.
- **Imports survive.** For each module on the list, read its imports, including `import('…')` calls. A **relative** import of a module that is not on the list breaks after install: link a spec for it. An import of a file that does not exist is already broken in the catalog: say so, because linking a spec cannot fix it. A relative path in a string counts the same way, as in `codeRef(here, './team', 'Team')` or `new URL('./team', import.meta.url)`. Look for these on purpose: a search for a type that did not install comes back empty instead of failing, so nothing later shows it. Ignore `import type`, `import { type T }` and commented-out lines.
- **A skill's tools come with it.** Install copies the skill's card but not the commands it names, so a command from this listing needs its own linked spec.
- **There is something to show and to install.** The name and summary are filled in, and the listing links what its kind must link (step 1).

These need a decision, not an automatic fail:

- An import **through `@cardstack/catalog/…`** keeps running the catalog's code. It works, but the taker cannot change that part, and a spec linked for it installs a copy nothing uses. Report it as "tied to the catalog", name the file, and say whether the importing file is this listing's own or shared with other listings. A shared file is a decision for the user, not a fix to make quietly.
- A service the code calls (an API, a proxy, AI credits), or a package no other listing imports, is something the taker needs to know about. If neither the summary nor a linked spec's readme mentions it, report it.
- A linked spec whose module no example uses, directly or through imports, is either extra, or a sign that the examples do not show it.

## 3. Is it worth listing

- **One job.** Say the job in one sentence without "and". If you cannot, it is two listings or an app.
- **Not already there.** Compare with every other listing of the same kind, and with the Pret UI specs (`Spec/*.json` adopting `pretui-component`), by name and description. Built on a Pret UI component: fine. Same name, different job: rename. Same job: fail, unless the summary says what this one does that the other does not. For a command, look at the host's own tools as well: the app may already do it.
- **Right kind.** The listing class matches what the taker gets, and links what that kind must link (step 1).

## 4. The shop window

- **Name and summary:** judge them against [`listing-summary.md`](../catalog-listing/references/listing-summary.md). Quote each line that breaks a rule. Rewrite only if asked.
- **True:** every claim in the summary and readme (a variant, an argument, a format, a behaviour) is in the source. Search for each; a claim you cannot find is a fail.
- **Thumbnail and images:** look at them. They show this listing's own example, are legible at tile size, and carry no account name, email or private workspace.
- **Categories and tags:** the same ones its nearest siblings use, so it turns up beside them in a filter.
- **Examples:** as many as the kind needs (step 1). Where that is two or more, different enough to show range (a variant, a state, a size), with believable data. **The first example is the one install opens and remix starts from**, so it must be the best one, not the first one made.

## 5. Can they use it

For each linked spec the taker would import (not internal helpers):

- The description says what it is for, in one sentence a search would match. An agent picks a spec from its `cardDescription` and `readMe` ([`catalog-reuse`](../catalog-reuse/SKILL.md)), so an empty one is never found.
- The readme has the import line, the smallest working usage, and the arguments or fields. Check each named argument against the signature in the source.
- For a card or app whose use is not obvious from opening it, a linked Skill or a readme section says how to start.

## 6. Seen rendered

- Run [`references/example-tiles.md`](references/example-tiles.md) for the tiles. It needs the listing deployed in a realm; on an unmerged pull request with no local stack this is "not run".
- Open each example in isolated and in edit. No error card, no blank region, nothing clipped. This is where an example with missing linked data shows up.

## 7. Taken

The only proof of "standalone". Run [`references/remix-check.md`](references/remix-check.md); its verdict is this step's result. No running app, or the listing is not deployed: "not run".

## 8. If it is a pull request

- It adds or edits only what the listing needs. If it removes, moves or renames anything, run [`references/removal-check.md`](references/removal-check.md): a path is the address other listings, skills and workspaces use.
- A file named in `packages/catalog/test-subset.json` in the boxel monorepo stays compatible with boxel `main`, and a boxel pull request that moves the pin follows (boxel's `catalog-test-subset` skill). When boxel's tests depend on the change, the two pull requests declare the pair (`catalog-pairing`).
- boxel-catalog is public: no ticket ids, private realm URLs or account names in the files, the title or the body.

## 9. Report

Lead with the verdict, then the table.

- **Not complete:** any fail. List what to fix, worst first.
- **Complete on paper:** no fail, but step 6 or 7 not run. Say which, and what it would take to run it.
- **Complete:** steps 2 to 7 pass with evidence, or do not apply to this kind.

| Check | Result | Evidence |
|---|---|---|

Mark each finding as **this listing's** (its own files) or **inherited** (a shared file other listings also use). For several listings, give one row per listing first, then the detail for the ones that fail. End with anything left behind: worktrees and scratch workspaces.
