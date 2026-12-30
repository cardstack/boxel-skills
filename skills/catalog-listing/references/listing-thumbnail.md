# Listing thumbnail

Part of [`catalog-listing`](../SKILL.md). Links are relative to this file.

Use this when a user asks to make or redo a listing's thumbnail for an app, card, component or field. The result is a zoomed-in redraw of the listing's own example in the catalog's house style, so its tile matches the others.

It takes two tools, both declared by this skill: `capture` takes the screenshot, and `generate-thumbnail` redraws it, saves it and links it to the listing. Run it in the Boxel app, on a listing in a workspace the user can write to.

Do not use it for a theme or skill listing: there is no prompt for either here.

## 1. Take the screenshot

Call `capture` on the listing's first example (`examples.0`), the one that shows it best:

- `card`: the example.
- `format`: `isolated`.
- `viewportWidth` 1280 and `viewportHeight` 960, which is the 4:3 shape of the tile.
- `deviceScaleFactor`: 2, so small text stays readable for the redraw.

It returns the picture's address in `captures[0].url`. Nothing is written to the workspace.

Look at the example itself with `realm.capture` at the same size ([`source-code-editing`](../../source-code-editing/SKILL.md)). If it is empty, broken or still loading, the redraw will be too: fix or change the example first. If the best part sits lower on the page, crop to it with `clipX`, `clipY`, `clipWidth` and `clipHeight`, all four together and close to 4:3.

If the listing has no example, stop and ask for one.

## 2. Write the prompt

Join the subject block for the listing's type, the house style and the steer. Fill in the name and summary from the listing. Keep the rest word for word: the shared wording is what makes the tiles look like one set.

**App or card listing:**

```text
Create a 4:3 landscape thumbnail for a tile in a software app catalog.

Subject: "<name>", an interactive card (a small app). <summary>

The attached image is a screenshot of the real card. Redraw that same card, in use and filled with realistic data, in its most appealing state. Keep its actual layout, colours, controls and typeface feel, and do not invent features it doesn't have. Simplify: keep the most recognisable region of the card, with fewer and larger elements, so it reads at a glance. Drop any browser or host-app chrome around the card. Compose it like a product hero shot.
```

**Component or field listing:**

```text
Create a 4:3 landscape thumbnail for a tile in a software component catalog.

Subject: "<name>", a UI component. <summary>

The attached image is a screenshot of the real component's demo page. Show the real component from it, in use and filled with realistic data, in its most appealing state. Keep its actual look (shapes, controls, typeface feel) and do not invent features it doesn't have. Drop the demo page's chrome: no example header, no description paragraph, no code block, and no "Interactive" / "Preview" / "Configured" section boxes or their labels. Show one hero instance of the component, very large, plus at most one or two smaller variations of it if that makes the picture richer. Compose it like a product hero shot, not a documentation page.
```

**House style, for every listing:**

```text
Fixed house style, identical on every thumbnail in the set:
- Background: deep indigo (#1b1340) with a soft violet (#6638ff) glow top-left and a faint teal (#00ffba) glow bottom-right. Nothing else in the background.
- <panel>
- Big and legible at 350 px wide: few elements, generous size, crisp vector-clean UI rendering.
- No title or caption outside the panel, no logo, no watermark, no device frame, no hands, no people (unless the subject itself shows a photo).
- Any text inside the panel is short, real, correctly spelled English.
```

`<panel>` is one of:

- App or card: `One rounded panel (large corner radius, soft drop shadow), centered, straight on with no tilt, filling about 78% of the width, with equal padding all round. The panel is the card itself, in the card's own background colour.`
- Component or field: `One white rounded panel (large corner radius, soft drop shadow), centered, straight on with no tilt, filling about 70% of the width, with equal padding all round. The component sits large inside it.`

**Steer, last:**

```text
For this one: keep exactly the content of the screenshot: the same title, headings, rows, labels, values and currency symbols. Do not add rows, sections, banners, status icons or anything from a second example, and do not rename anything. You may drop the least important rows or regions to make what remains larger.
```

Without the steer, the model draws things the summary mentions but the screenshot does not show. When a result misses, keep the steer and add one sentence about the miss.

## 3. Redraw it

Note the listing's current `cardInfo.cardThumbnail` link, so it can be put back. Then call `generate-thumbnail`:

- `prompt`: the text from step 2.
- `sourceImageUrl`: the `captures[0].url` from step 1.
- `targetRealmIdentifier`: the listing's workspace.
- `targetPath`: the folder that holds the current thumbnail, or `ListingThumbnails`.
- `targetCardId`: the listing. The tool links the new image as its `cardInfo.cardThumbnail`.
- `cardName`: the listing's name, for the file name.
- `llmModel`: `openai/gpt-image-2.6-sunburst`. The existing tiles come from this model, and the default model draws a different style.
- `aspectRatio`: `4:3`, the shape of the tile.

Each call spends the user's credit and waits for their approval.

If the call fails, tell the user the reason it gives, and ask before trying another model. "Not whitelisted" means this Boxel server doesn't allow the address the model answers on: calling again won't help, and someone who runs the server has to allow it.

## 4. Check it

Look at the new image with `realm.capture`, beside the example:

- Every title, label, number and currency symbol matches the example, and nothing was invented.
- It is 4:3, and one panel fills most of the picture.
- It still reads at 350 px wide.

If it misses, add to the steer and call `generate-thumbnail` again; the new image replaces the link. After two misses, show the user the best one and ask. If none is good enough, put the old link back.

The tool never overwrites a file, so the old thumbnail and any rejected tries stay in the folder. Name them to the user, and delete one only if they agree and nothing else links to it.
