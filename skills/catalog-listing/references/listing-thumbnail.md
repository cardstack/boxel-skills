# Listing thumbnail

Part of [`catalog-listing`](../SKILL.md). Links are relative to this file.

Use this when a user asks to make or redo a listing's thumbnail for an app, card, component or field. The result is a zoomed-in redraw of the listing's own screenshot in the catalog's house style, so its tile matches the others. It is not a capture.

Do not use it for a theme or skill listing: a theme has no screenshot, and neither has a prompt here.

## 1. Find the starting image

Read the listing JSON. The starting image is the file `images.0` links: a PNG, JPEG or WebP in the listing's own workspace. The link is relative to the listing file.

If there is none, stop and ask the user to add a screenshot of the filled-in example. `realm.capture` cannot supply it: a capture is only for you to look at, and is not saved as a file.

Look at the screenshot first. If it is empty, broken or shows the wrong example, the redraw will be too, so get a better one.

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

## 3. Make the image

In the app, call `realm.images.generate` in a `run-realm-code` run ([`source-code-editing`](../../source-code-editing/SKILL.md) has its limits):

- `prompt`: the text from step 2.
- `sourceImageUrl`: the screenshot's path from the workspace root.
- `path`: a new file name beside the current thumbnail. The call refuses a name that is already taken.
- `llmModel`: `openai/gpt-image-2.6-sunburst`. The existing tiles come from this model, and the default model draws a different style.

The run spends the user's credit and waits for their approval, so say how many images you will make. The call has no size setting; the prompt is what asks for 4:3.

If the model is refused, tell the user, and ask before trying another.

## 4. Check it, then link it

Look at the new file with `realm.capture` before linking it, beside the screenshot:

- Every title, label, number and currency symbol matches the screenshot, and nothing was invented.
- It is 4:3, and one panel fills most of the picture.
- It still reads at 350 px wide.

If it fails, add to the steer and make it again under another new name. After two misses, show the user the best one and ask.

Then set the listing's `cardInfo.cardThumbnail` link to the `path` the call returned, written relative to the listing file. The extension can differ from the one you asked for. Leave the old thumbnail and any rejected tries in place, name them to the user, and delete them only if they agree and nothing else links to them.
