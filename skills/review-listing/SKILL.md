---
name: review-listing
description: 'Use when asked whether a catalog listing is complete or ready to list: "review the listing", "review this listing PR", "is it ready to list", "what is this listing missing", "is it standalone", "can someone remix this", "does Use work", "does it install cleanly", "check the example tiles". Checks that the listing shows well in the catalog, that it arrives whole and working when someone takes it with Use, Install or Remix, and that a person or an agent can tell how to use it. Returns a verdict with evidence for each check and changes nothing.'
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
- `scripts/check.py`: the static check of step 2.

## 1. Resolve what to review

- **Listing path or folder:** read it from a checkout of `cardstack/boxel-catalog`, without changing that checkout.
- **Pull request or branch:** `gh pr diff <n> --repo cardstack/boxel-catalog --name-only`, keep the `*Listing/*.json` files, and check the branch out in a throwaway worktree (`git worktree add --detach`). Never switch the user's checkout.
- **A listing still in a workspace:** it has no catalog checkout yet, so step 2 is "not run" until its submission opens a pull request. The other steps run against the workspace.
- **Every listing:** say the count first, and run only step 2 unless asked for more.

## 2. Run the static check

From a terminal, in this skill's folder:

```sh
python3 -I scripts/check.py <catalog-root> <listing.json>...
```

It reads files only and needs a boxel-catalog checkout. Where no terminal is available, this step is "not run"; the list below says what it would have caught, so check those by reading the files.

Every BLOCK is a fail. Read each WARN and decide; do not paste them through. What the script knows, from `packages/runtime-common/catalog.ts` in the boxel monorepo and `commands/listing-install.ts` in the catalog: install copies **the module of each linked spec** and **the module of each example, supporting card and card they link to**, byte for byte, keeping their paths. It follows no imports and rewrites none. So:

- A copied module that imports an uncopied one **by relative path** breaks after install. Fail.
- A copied module that imports **through `@cardstack/catalog/…`** keeps running the catalog's code. It works, but the taker cannot change that part, and a spec linked for it installs a copy nothing uses. Report it as "tied to the catalog", name the file, and say whether the importing file is this listing's own or shared with other listings. A shared file is a decision for the user, not a fix to make quietly.
- `info` lines list outside packages and hard-coded hosts. A package the app does not provide, or a host the code calls (an API, a proxy, AI credits), is a dependency the listing must declare in its summary or readme.

## 3. Is it worth listing

- **One job.** Say the job in one sentence without "and". If you cannot, it is two listings or an app.
- **Not already there.** Compare with every other listing of the same kind, and with the Pret UI specs (`Spec/*.json` adopting `pretui-component`), by name and description. Built on a Pret UI component: fine. Same name, different job: rename. Same job: fail, unless the summary says what this one does that the other does not.
- **Right kind.** The listing class matches what the taker gets (the script checks that a spec of that type is linked).

## 4. The shop window

- **Name and summary:** judge them against [`listing-summary.md`](../catalog-listing/references/listing-summary.md). Quote each line that breaks a rule. Rewrite only if asked.
- **True:** every claim in the summary and readme (a variant, an argument, a format, a behaviour) is in the source. Search for each; a claim you cannot find is a fail.
- **Thumbnail and images:** look at them. They show this listing's own example, are legible at tile size, and carry no account name, email or private workspace.
- **Categories and tags:** the same ones its nearest siblings use, so it turns up beside them in a filter.
- **Examples:** at least two, different enough to show range (a variant, a state, a size), with believable data. **The first example is the one install opens and remix starts from**, so it must be the best one, not the first one made.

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

- It adds or edits only what the listing needs. No file is moved or renamed: paths are other listings' import addresses.
- A file named in `packages/catalog/test-subset.json` in the boxel monorepo stays compatible with boxel `main`, and a boxel pull request that moves the pin follows (boxel's `catalog-test-subset` skill). When boxel's tests depend on the change, the two pull requests declare the pair (`catalog-pairing`).
- boxel-catalog is public: no ticket ids, private realm URLs or account names in the files, the title or the body.

## 9. Report

Lead with the verdict, then the table.

- **Not complete:** any fail. List what to fix, worst first.
- **Complete on paper:** no fail, but step 6 or 7 not run. Say which, and what it would take to run it.
- **Complete:** steps 2 to 7 pass with evidence.

| Check | Result | Evidence |
|---|---|---|

Mark each finding as **this listing's** (its own files) or **inherited** (a shared file other listings also use). For several listings, give one row per listing first, then the detail for the ones that fail. End with anything left behind: worktrees and scratch workspaces.

## When the script is wrong

When `scripts/check.py` raises a false alarm, fix the script, not the report. Run it over every listing on catalog `main` before and after the change, and keep the change only if no real finding disappears.
