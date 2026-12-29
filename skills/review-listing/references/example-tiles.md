# Example tiles — is each fitted example complete

Part of [`review-listing`](../SKILL.md). Links are relative to this file.

_Capture each example as the tile the listing page shows, and find the ones with a placeholder where content should be._

A listing shows its examples as fitted tiles, on the Examples tab and on the Summary panel. A tile is **incomplete** when it renders, but with a placeholder where real content should be. This file asks only "is anything missing". Spacing, proportion and overflow across the sixteen fitted sizes belong to [`fitted-formats.md`](../../boxel/references/fitted-formats.md) and [`design-review`](../../design-review/SKILL.md).

## 1. Resolve the listings

- **One listing:** the URL given. A folder name means the listing JSON under that folder's `CardListing/`, `AppListing/`, `ComponentListing/`, `FieldListing/`, `SkillListing/` or `ThemeListing/`.
- **Every listing:** list them from a boxel-catalog checkout without touching its working tree: `git ls-tree -r --name-only origin/main | grep -E '(^|/)(Card|App|Component|Field|Skill|Theme)Listing/[^/]+\.json$'`. Say the count before capturing, and ask before going past about twenty listings in one run.

The default realm is the production catalog, `https://app.boxel.ai/catalog/`. Use another only when asked.

## 2. Get each listing's examples

```sh
curl -s -H 'Accept: application/vnd.card+json' <listing-url>
```

The examples are the `relationships` keys `examples.0`, `examples.1` and so on. Each `links.self` is relative to the listing URL. Keep the order: the first two are the ones the Summary panel shows.

Record a listing with **no examples** separately, unless it is a skill listing, which needs none. That is a finding about the listing, not about a tile.

## 3. Capture

[`capture.md`](../../design-review/references/capture.md) has the tools and their limits, in the app and from a terminal. What is particular to a listing:

- The envelope is `396x176`, an example tile on the listing page at 1280 wide: `npx boxel capture <card-url> --format fitted --envelope 396x176 --dsf 2 --out <scratch-dir> --json`.
- For a full check of one listing, add one small tile, one wide strip and one tall card from the size table in [`fitted-formats.md`](../../boxel/references/fitted-formats.md). For every listing, one envelope for each example keeps the run affordable.
- For more than a handful, write one `--spec` batch for each listing. Check `status: "ok"` in the manifest: a capture that failed is reported, never skipped silently.
- In the app, capture the listing's Examples tab, which renders the tiles.

## 4. Judge each image

Look at every image yourself. A tile is incomplete if any of these is visible:

| Sign | Usually means |
|---|---|
| "?" or a generic glyph in the icon or avatar square | the card type has no icon, or the template falls back to a default |
| Empty image area, grey box, broken-image mark | thumbnail or image field unset on the instance, or a link that did not load |
| Title blank, "Untitled", the card type's name, or a raw id | no name or title set, or the template reads the wrong field |
| A large empty band between header and footer | the template has nothing to show at this size |
| Only the type label and a title, on a card that clearly has more | no fitted template was written, and the default is showing |
| Spinner, skeleton, error text | not settled, or the card errors in fitted |

A piece missing at one envelope and not at another is still a finding; say which size. A labelled placeholder that the build check allows in a media slot ([`build-check.md`](../../design-review/references/build-check.md), check 3) is still a finding here: a catalog example shows the real thing.

## 5. Find the cause before suggesting a fix

For each incomplete tile, read the card's JSON and the fitted template in its `.gts`, and say which it is:

- **Instance data:** the field the template wants is empty on this instance. Fix that example, or reorder the listing's `examples` so a complete one comes first.
- **Card definition:** no icon (`static icon`), no fitted template, or a hard-coded placeholder. One fix in the `.gts` repairs every example of that type.
- **Load failure:** a linked image or card did not resolve. Check the link.

State the cause as read from the files, and mark it a guess if you did not open them.

## 6. Report

One row for each listing, worst first:

| Listing | Examples | Incomplete | What is missing | Cause |
|---|---|---|---|---|

Then, for each incomplete example: its URL, the image, and whether it is one of the first two, which show on Summary without a click and so matter more. Group the findings by cause when one repeats, because the fix differs.

End with totals: listings checked, examples captured, examples incomplete, captures that failed. Say what was not checked: an example that was not captured is not a pass. Change nothing; a fix is a separate request.
