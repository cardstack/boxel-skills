# Surface Modes, Spatial Tests & Scoped Refinement

Part of [`boxel-design`](../SKILL.md). Decides **how far** a governing `DetailedStyleReference` or `BrandGuide` should reach into a card's layout, and how to handle follow-up refinements (`bolder`, `quieter`, `delight`) without breaking the established visual world.

## 1. The Four Surface Modes (Design Appropriateness)

Choose the mode from **what the person came to do on this card**, not from the company's industry. Record it alongside the governing style direction.

| Mode | Examples | How far the governing `StyleReference` / `BrandGuide` reaches |
| --- | --- | --- |
| **`Operate`** | Dispatch console, incident triage, invoices, CRM, admin desk | **Type, palette, density, and ONE signature move only.** Never let the world supply a costume layout or replace standard Pret UI controls (`Button`, `Select`, `SegmentedControl`, `Checkbox`). A working screen must never read like a poster or a fictional terminal bezel. |
| **`Read`** | Annual shareholder proxy notice, knowledge doc, postmortem report, essay | **The style owns the frame** (masthead, hairline rules, ground, section openers, data tables, callouts); **the reading column stays calm** (`45–75ch` measure, high contrast, zero ornament performing behind text). |
| **`Persuade`** | Product launch brief, pricing tier, event invite, offer page | **The style carries the page structure** while exposing the concrete working action in the first viewport (not a decorative link pointing elsewhere). |
| **`Experience`** | Softball after-party poster, coffee tasting sheet, vinyl listening bar, zine drop, showcase | **The style owns the whole canvas** (ticket stub, scoreboard, vinyl sleeve, pressroom job ticket) — while every interactive control stays unmistakably clickable and contrast-safe in both Light and Dark modes. |

> **Self-check:** Cover the card's title. On `Operate`, does it still read as a clean, operable tool of its category? On `Read`, can you read comfortably while still recognizing whose publication it is? On `Persuade` / `Experience`, would it fail the Swap Test if dropped onto an unrelated product?

## 2. Anti-Rut Check (Before Authoring the Style Card)

Before writing a `DetailedStyleReference`, name two ruts and reject both unless the brief explicitly asks for them:

1. **The category default** (the sterile gray SaaS form, 3-column icon grid, or purple/cyan gradient every model emits unprompted).
2. **The second-order "tasteful AI" opposite** (reflexive warm cream `#FBF9F5`, editorial serif + mono, terracotta/sage accents, and `//` headings on a domain that never asked for an apothecary catalogue).

Derive palette, typography, geometry (`--radius`, border weight, divider strategy), and one domain-earned signature from the **actual occasion and audience** (an annual shareholder meeting vs. a softball league after-party should share zero compositional habits even though both consume the exact same Theme Contract tokens).

## 3. Fast Structural Checks

- **Skeleton Test:** Strip the copy mentally. Does the bare hierarchy, spacing rhythm, and `StyleReference` geometry alone communicate what this card is and what matters most? If it only works once the words return, the design is flat.
- **Squint Test:** Blur the render. Can you still trace primary → secondary → supporting groups in reading order through deliberate contrast between tight groups and generous separation?
- **Working Memory Rule:** Keep **≤ 4 concurrent options or actions** visible at any decision point (1 primary action, 1–2 secondary; group the rest). Never present a flat wall of 8+ equal-weight buttons or filters.

## 4. Scoped Refinement Registers (`Bolder` · `Quieter` · `Delight`)

When refining a card whose `DetailedStyleReference` is already established, preserve the world and everything outside scope:

- **`Bolder`:** Never bolt on random effects, gradients, or extra fonts. Amplify what the governing `StyleReference` *already owns* (turn up its display scale, color-blocked band, or signature motif on **one** focal peak) and quiet everything around it so the move lands.
- **`Quieter`:** Reduce saturation (~70–85%), soften font weights and border contrast, and remove decorative motion — **without collapsing to generic gray-on-white** ("quiet without intent collapses to generic"). Keep the type hierarchy and POV intact.
- **`Delight`:** Define one motivated moment tied to real stakes (a milestone completion, an orienting empty state, an empathetic recovery state) — never a celebration for an ordinary click, never delaying the task, and still pleasant on the 100th use.
