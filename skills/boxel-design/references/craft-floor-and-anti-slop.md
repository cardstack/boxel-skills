# Craft Floor & Anti-Slop Checklist (The Motivated Move)

Part of [`boxel-design`](../SKILL.md). Read immediately before authoring or reviewing any card UI template. A governing `DetailedStyleReference` or explicit user brief may earn an exception to a category default, never to an accessibility or honesty ban.

## The Core Philosophy: The Motivated Move

In cinema, an unmotivated camera move is just a director showing off a trick. In UI, every color, border, badge, icon, and motion must **orient the user, communicate state, or carry the governing StyleReference**.

> **Summary rule:** If a design choice only exists to announce that the creator knew how to make it — or because "it looked too plain without it" — delete it.

## The Eight LLM UI Smells to Refuse

| # | Smell | What it looks like | Fix |
| --- | --- | --- | --- |
| 1 | **Monospace eyebrows & tactical furniture** | `01 // OVERVIEW — ACTIVE \| 37 UNITS` stamped above every heading | Delete the eyebrow. Let the heading speak. Reserve monospace for genuine data, code, timecodes, or serial numbers. |
| 2 | **Context leakage in copy** | `"Processed locally in your browser"`, `"Real services, no mocks"`, `"Your upload is in the queue"`, or raw DB field names (`relation: known` → `"known people"`) | Audit every string through the user's eyes. Describe the user's task, never the backend, prompt brief, or build stack. |
| 3 | **Pulsing badges & fake perpetual telemetry** | Animated green radar dots; perpetual `ACTIVE`, `LIVE`, `SYNCED`, or `VERIFIED` pills on static pages | Show badges only for dynamic, exceptional, or decision-relevant states (`OVERDUE`, `DISCONNECTED`, `SYNCING`). Never animate a badge unless work is actually in flight. |
| 4 | **Generic purple / aurora monoculture** | Unprovoked `#6366f1` / `#8b5cf6` primaries, 135° gradients, blurred radial aurora blobs, decorative `backdrop-filter: blur()` | Ground the palette in the governing `DetailedStyleReference`. Prefer flat, confident semantic surfaces (`var(--card)`, `var(--primary)`). |
| 5 | **Card inception & fingernail tabs** | Cards nested inside cards inside an identical `repeat(auto-fit, ...)` grid; colored accent stripes down one side of a rounded box | Separate groups with whitespace, proximity, and hairline rules first. Make the primary work area asymmetric and clearly dominant. |
| 6 | **Emoji & icon over-decoration** | `🚀 Fast`, `✨ Smart`, `💡 Tip` in headings or buttons | Never use emoji as UI icons. Use `@cardstack/boxel-icons/*` or a single-weight authored SVG only where it adds clarity. |
| 7 | **Performative marketing copy** | *Elevate, Supercharge, Unleash, Streamline, Empower, Unlock, Seamless*; `"It's not just a X — it's your Y"`; helper sentences repeating a button's label | Write literal, plain-spoken nouns and verbs (`"Assign issues and ship releases"`, `"Projects"`). |
| 8 | **Second-order "tasteful AI" trap** | Reflexive warm oatmeal (`#FBF9F5`) + Fraunces/Playfair + JetBrains Mono + terracotta/sage + `//` headings on every domain | Match the occasion and surface mode ([`surface-modes-and-refinement.md`](surface-modes-and-refinement.md)). An enterprise inventory tracker is not a 19th-century apothecary catalogue. |

## Mechanical Craft Floor (Verify Before Shipping)

- **Contrast & colored surfaces:** Body/placeholder ≥ 4.5:1, large text ≥ 3:1 in **both** Light and Dark modes. Never place neutral gray text on a colored surface — tint secondary text from that surface's foreground or hue (`color-mix`).
- **Dark-mode perceptual compensation:** Light text on dark grounds needs slightly more line height, subtle tracking relief, and layered surface luminance (`--background` vs `--card` vs `--muted`) rather than flat black or heavy drop shadows.
- **Typography discipline:**
  - Body prose measure `45–75ch`; wrap Markdown fields in Pret UI `<Prose>`.
  - Use `text-wrap: balance` on headings and `text-wrap: pretty` on body paragraphs.
  - Use `font-variant-numeric: tabular-nums` on financial columns, KPIs, scores, and timecodes.
  - Clear scale and weight separation between display, body, and metadata — avoid adjacent sizes/weights doing different jobs.
- **Spacing cadence:** Tight inside groups, generous between groups; always more space *above* a heading than *below* it.
- **Real states & honest controls:** Every rendered control works (never fake `<span>Save</span>`); wire loading/busy, disabled, empty, error (`role='alert'`), and `:focus-visible` states.
- **Zero unmotivated chrome:** No section numbers (`01 / 02 / 03`) unless sequence carries meaning; no sparklines or progress rings standing in for absent data; no hard offset shadows (`4px 4px 0`) outside a genuinely brutalist world.
