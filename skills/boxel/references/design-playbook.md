# Design Playbook — Theme → Mockup → Refine → Derive

> This playbook replaces the "build a fitted layout from a recipe" approach. The design decisions come first and live in the Theme; the templates arrange them on its tokens. Use it for any card a person will look at. Skip it only for utility cards.

## Why this exists

The cards that look best in this workspace share one thing: **they were designed by an agent that hadn't been told what design rules to follow.** A specific palette. Named fonts. Deliberate sizes. Real editorial decisions.

Modern Sonnet/Opus models have strong intrinsic visual taste from training on Pentagram-quality work. When unconstrained, they reach for those decisions. When the skill tree prescribes tokens, ratios, layout patterns, the ceiling drops to "fine." This playbook keeps that taste in charge: the Theme holds the decisions taste makes, decided first, and the mockup arranges them.

**Trust your intrinsic design taste. This playbook is a process, not a CSS rulebook.** If a colour is right for this card, it goes into the Theme and the template uses its token. If Inter is the right font, name it. If your layout doesn't need container queries, don't reach for them. The cards that look best in this realm were built by NOT following a rulebook.

---

## Planning before code — Stage 0 (mandatory for card families)

The kits that come out looking pedestrian skipped this stage. They jumped straight to `static isolated`, found their schema thin, and the fitted view ended up as "name + one number." Don't do that.

For any card family with **2+ related CardDefs**, produce these planning artifacts as a writeup BEFORE any real `.gts` schema is written. The source workspace for this pattern is `app.boxel.ai/.../actual-duck-82` (data-model-plan.gts, architecture-plan.gts, micro-mockups.gts) — each one is a CardDef whose `static isolated` IS the plan document, optionally pushed to the realm so the user can review.

| Stage 0 step | Deliverable | Format |
|---|---|---|
| 0a. Goal | One paragraph: what the family does, who it serves, the single deliverable. | Prose in a plan card OR `.md` |
| 0b. Brief | What makes this UNIQUE and IMPORTANT for users. Why a person would adopt this over their current spreadsheet/Notion/Airtable. The one-line value prop + the three concrete user moments. | Prose in the same card |
| 0c. Data model | CardDef list + FieldDef list + relationships, as an ASCII data-flow diagram. Show which fields are sensitive vs shared. Show which fields have computed values. | ASCII diagram, fenced. See "ASCII data-model template" below. |
| 0d. Sample data | 3-5 instances of each CardDef, written as plain-prose dossiers. The names, the numbers, the dates, the photo captions. Real-feeling content, not lorem ipsum. Records are invented freely; copy about the user's real business needs a source ([`critical-rules.md`](../../boxel-design/references/critical-rules.md) → *Never invent proof*). | Markdown bullets or a `Sample Data` card. |
| 0e. ASCII layout | A box layout for the `isolated` template of each CardDef. What's at the top-of-the-fold, what's eyebrow vs headline vs meta, where the image goes, what the divider strategy is. Name the frame and navigation component (a Pret UI app shell or sidebar Spec, or `none: hand-rolled because <reason>`), so stage 1 is not built on a shell that gets rewritten. | ASCII art with labels. See "ASCII layout template" below. |
| 0f. Micro mockups | Sketch each format (isolated, embedded, fitted, edit) at desktop AND mobile. Hi-fi mockups — exact placement, real fonts named, the divider strategy decided, what gets cut when the card shrinks to fitted. | A `MicroMockups` CardDef whose `static isolated` IS the mockup board. See `app.boxel.ai/.../actual-duck-82/micro-mockups.gts` for the shape. |

These stage-0 artifacts can ship in the realm as actual cards (the `actual-duck-82` approach — `ArchitecturePlan`, `DataModelPlan`, `MicroMockups` are all CardDefs whose isolated view IS the plan document). That lets the user review and revise the plan visually in the same app where the eventual cards will live. Push them to the realm BEFORE writing the production CardDefs.

### ASCII data-model template

```
┌─────────────────────────────────────────────────────────────────────────┐
│                       <kit name> · DATA FLOW                             │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│   User does X:                                                           │
│      "Akane finished assessment 3, scored 18/20"                         │
│                          │                                               │
│                          ▼                                               │
│                ┌─────────────────┐                                       │
│                │  AI INTERPRETS  │                                       │
│                └────────┬────────┘                                       │
│                         │                                                │
│         ┌───────────────┼───────────────┐                                │
│         ▼               ▼               ▼                                │
│   ┌──────────┐   ┌──────────┐   ┌──────────┐                             │
│   │ EntryA   │   │ EntryB   │   │ EntryC   │   ← structured CardDefs     │
│   └──────────┘   └──────────┘   └──────────┘                             │
│         │                                                                │
│         ▼                                                                │
│   ┌──────────────────┐                                                   │
│   │ Queries + Reports│                                                   │
│   └──────────────────┘                                                   │
└─────────────────────────────────────────────────────────────────────────┘

Multi-realm security:
  Sensitive realm: FullProfile, ParentInfo, CustodyNotes
  Operational realm: PublicStub, PublicSummary
  Shared realm: ActivityFeed, LessonPlans
```

### ASCII layout template

```
┌─ ISOLATED ─────────────────────────────────────────────────────────────┐
│  EYEBROW · CATEGORY · STATUS                                            │
│                                                                         │
│  ┌─────────────────────────────────┐  HEADLINE                          │
│  │                                 │  (large serif, 1 line)             │
│  │     HERO IMAGE (16:9)            │                                   │
│  │                                 │  subtitle / kicker                  │
│  └─────────────────────────────────┘                                   │
│                                                                         │
│  ┌─── meta row ───┐                                                     │
│  │ AUTHOR · DATE · READ TIME · PRICE · RATING                           │
│  └────────────────┘                                                     │
│                                                                         │
│  ─── hairline ────────────────────────────────────────────────────────  │
│                                                                         │
│  BODY: 2-column flowing markdown                                        │
│         linksToMany side rail                                           │
└─────────────────────────────────────────────────────────────────────────┘

┌─ FITTED (tall, 100×200) ──┐   ┌─ FITTED (wide, 300×100) ─────────────┐
│  HERO                      │   │                       HEADLINE        │
│  IMAGE                     │   │  HERO IMAGE           subtitle        │
│                            │   │  (square)             ── meta dot     │
│                            │   │                       category        │
│ ──────                     │   └───────────────────────────────────────┘
│ HEADLINE (truncated)       │
│ meta · meta                │   ┌─ EMBEDDED (variable) ────────────────┐
│ price/key fact             │   │ HERO   HEADLINE                       │
│                            │   │  IMG   subtitle                       │
└────────────────────────────┘   │        meta · meta · meta             │
                                  └───────────────────────────────────────┘
```

### Why stage 0 fixes the pedestrian-fitted problem

Without stage 0, the agent reaches for `name`, `description`, `date` as fields — three thin strings, and the fitted view becomes "title in big type, description truncated, date as muted small text." That's pedestrian because **the data isn't rich enough to compose with**.

Stage 0 forces the agent to:
- Identify the one or two SIGNATURE fields that make this card visually distinctive (a hero image, a price, a rating, a status pill, a brand mark).
- Decide BEFORE writing schema what the fitted view's job is — show the price? show the photo? show the badge?
- Write sample records with real names, real prices, real photographs (records only: copy that claims something about the user's real business needs a source, per [`critical-rules.md`](../../boxel-design/references/critical-rules.md) → *Never invent proof*) (URLs into the realm or attached). Lorem ipsum produces lorem-ipsum-looking cards. Which image goes in each media slot, and never a guessed URL: [`sample-images.md`](../../boxel-file-def/references/sample-images.md).

Then the mockup has substance to arrange.

### Stage 0c — cycle discipline (thunk-by-default)

While drafting the Data Model Plan, mark every `linksTo` / `linksToMany` whose target is **another CardDef in the same kit**. Every one of those — on BOTH sides of the cycle — uses the `() => Class` thunk form:

```ts
// Both sides of every kit-internal cycle
@field style = linksTo(() => Style);
@field designer = linksTo(() => Designer);
@field referenceProjects = linksToMany(() => Project);
```

Bare `linksTo(X)` works ONLY when X is fully evaluated by the time the field decorator runs. Inside a kit with back-edges (Project ↔ Style, Project ↔ Designer, Project ↔ Material, etc.), the timing is unreliable and `cardOrThunk was undefined` fires at runtime with lint and TypeScript both clean. Defensive thunk-by-default for every linksTo in a kit is the spelling of the operator, not an opt-in.

Add a "thunk" column to the field table in your DataModelPlan card; every row that links to another kit card gets a ●.

### Stage 0f IS a mockup deliverable

The Micro Mockups card (stage 0f) is not "make a hi-fi rendering of each format." It's "apply the Pentagram-art-director / internal-taste-maker brief to EACH CardDef in the family, in advance, so production has a drama target to copy." Without this framing, mockups land as competent editorial layout with no signature gesture, and the production agent copies what it sees — pedestrian.

For each CardDef, before laying anything out, answer in source comments above its mockup section:

```
// AUDACIOUS MOVE: what makes this card unmistakable? (one sentence)
// PENTAGRAM WOULD: what would a great art director ALWAYS do here? (one sentence)
// TASTE MAKER REFUSES: what safe move did you decide NOT to make? (one sentence)
```

Then layout.

### Stage 0f — content matrix per format (MANDATORY)

Every CardDef in the mockup MUST have an explicit per-format content inventory. Not "fitted goes in a CQ grid" — that's layout. The inventory is content: what fields appear, what wording register, what's omitted at each size.

```
## <CardName> · content matrix

isolated:      full document — every field, formal register
               hero: <field>
               ribbon: <fields>
               body: <fields>
               footer: <fields>

embedded:      identification + 2-3 status fields
               hero: <field>
               meta: <field>, <field>
               wording: <register note>

fitted/large:  hero 60% + caption 40%
               fields: <name>, <category>, <year>
               hidden: <list>

fitted/medium: caption compresses
               fields: <name>, <category>
               hidden: <list>

fitted/small:  name + status only
               fields: <name>, <dot>

atom:          single line, abbreviated wording
               fields: <name>, <dot>
               wording: $61.3k not $61,320

edit:          sectioned form
               section "Identity": <fields>
               section "<...>": <fields>
               special editors: <fields>
               read-only (computed): <fields>
```

Same data renders differently across formats. A Quote isolated says:

> Estimate № 0247 · The Hawthorne Bungalow · prepared for the Hawthorne Family of Portland, Oregon · 14 line items totaling $61,320 · valid 60 days

A Quote fitted says:

> Q0247 · Hawthorne · $61.3k · pending

A Quote atom says:

> Q0247 · $61.3k

The production agent copies these specs. Without them, fitted/embedded/atom land as "show the number and date" — data-empty cards that look styled but inform nothing. (See NBJ Quote fitted, which shipped with no customer name, no project name, no amount until corrected.)

---

## The four stages (after planning)

| Stage | Goal | Deliverable | Variables? |
|---|---|---|---|
| 1. Theme first | Decide the design DNA | A catalog Theme that fits, or a new `StructuredTheme` (or richer) holding the palette, fonts and radius, linked from every instance | — |
| 2. Mockup | Make it look right at full size | `static isolated` template on the Theme's tokens | YES |
| 3. Refine | Fix what looks wrong in the theme | Changes to the Theme card; the template keeps reading tokens | YES |
| 4. Derive | Take the identity to constrained formats | `fitted` + `embedded` + (optional) `atom`, all consuming the theme. **Fitted MUST feature the card's media.** | YES |

Push to the realm after each stage so you can compare visually.

**Stages 1 to 3 are one build, and the Theme comes first.** The mockup is written on the Theme's tokens from its first line, so no colour literal ever enters a template: a colour, font or radius the Theme lacks is added to the Theme, then used as a token. A design build ends with a theme card linked from every instance and no colour literal in any card's styles; a reply that reports the build done with a literal left in a template is wrong.

---

## Stage 1 — Theme first

**Decide the Theme before the first template.** Search the catalog for a `Theme` instance (`catalog-reuse`: an instance search, for content to point a relationship at), or use the one an earlier search found: when a catalog Theme fits the feel, link it from every instance and move on. Otherwise write a new one now, from the feel the prompt or the user chose ("calm and green", "warm and bookish", or the *How should it feel?* answer): that feel is the decision. When the request names no feel, choose one that suits the subject and name it in the last message: a missing feel is a decision left to you, not a reason to skip the Theme. Only a utility card (a settings or data-only record) keeps Boxel's defaults and links no Theme.

Put every decision the feel implies into the theme: the palette, the faces, the radius. The Theme card IS the design DNA, and the mockup reads it.

**Use a `StructuredTheme` (or richer), never the bare `Theme` card.** Write your values into `rootVariables` / `darkModeVariables` / `typography` under the contract's names, listed in `boxel-ui-guidelines/references/theme-token-contract.md`. Which subclass to start from (`StyleReference`, `DetailedStyleReference`, `BrandGuide`) is decided in the ThemeCard Types table of `boxel/references/theme-design-system.md`.

**Map each decision onto a contract role — don't invent names:**

- **Color** — primary text → `foreground`, muted text → `mutedForeground`, page → `background`, raised surface → `card` + `cardForeground`, border/divider → `border`, the one accent → `accent` + `accentForeground` (or `primary` + `primaryForeground` if it carries the action).
- **Typography** — the display face → the `heading` slot's `fontFamily` (and `sectionHeading`, `subheading` if they share it), body face → `fontSans` plus the `body` slot, mono → `fontMono` only if used. Weights, line-heights, and tracking go into the matching slot; an uppercase micro-label's `0.22em` is the `eyebrow` slot's `letterSpacing`.
- **Scale / rhythm** — a deliberate spacing scale becomes `spacing` (a quarter of the base unit: `0.25rem` for a 16px rhythm) and `themeScale`. Skip if the spacings were ad-hoc.
- **Radius / shadow** — one base `radius`; the `--boxel-border-radius-*` steps derive from it at runtime, so there is nothing else to set. Shadows are the `shadow*` fields (`shadow2xs` … `shadow2xl`).

**Don't fill tokens the design doesn't use.** A theme that sets six fields and inherits the rest is right if the design makes six decisions; a fully-populated palette copied from a template is wrong.

**Theme card JSON shape:**

```json
{
  "data": {
    "type": "card",
    "attributes": {
      "cardInfo": { "name": "<Theme Name>", "summary": "<one-line>", "notes": null, "cardThumbnailURL": null },
      "rootVariables": { "background": "#fdfcf8", "foreground": "#0f172a", "mutedForeground": "#64748b", "accent": "#b91c1c", "accentForeground": "#ffffff", "fontSans": "'Inter', sans-serif", "spacing": "0.25rem" },
      "darkModeVariables": { "background": "#0f172a", "foreground": "#f1f5f9", "mutedForeground": "#94a3b8" },
      "typography": { "heading": { "fontFamily": "'Lyon Display', serif", "fontWeight": "300" }, "eyebrow": { "letterSpacing": "0.22em", "fontWeight": "700" } }
    },
    "meta": {
      "adoptsFrom": { "module": "@cardstack/base/structured-theme", "name": "default" }
    }
  }
}
```

`cssImports` is derived from the font stacks (`boxel-ui-guidelines/references/font-loading-theme-card-owns-imports.md`). Push the theme card and link it from every instance (`cardInfo.theme`), or compute `cardTheme` on the card type.

---

## Stage 2 — Mockup pass (the design challenge), on the Theme's tokens

The mockup is written on the stage-1 Theme: every colour, font and radius is a `var(--*)` from it; sizes and layout are free. A colour the Theme lacks goes into the Theme first.

**Read the surface first.** For a tool, desk, admin, dashboard, back office, CRM or similar, read [`surface-types.md`](../../boxel-design/references/surface-types.md) and take the shell from it (an admin, dashboard or back-office surface opens on a fixed sidebar and a scrolling content area, not a masthead over a list) before drawing the mockup.

**Read the Look check first.** When the build starts from a brief, read the `Look:`, `Surface:` and `Real details:` lines in its `designDirection` field (written by `boxel-design`'s *Look check*, which asks them if they are missing). `Look:` steers the mockup; `Surface:` sets the shell; `Real details:` sets what the sample content may claim about the user's business (`leave sections out` omits those sections, `concept (demo mode)` allows invented proof tagged "Sample"). A resumed session reads them from the brief, not from memory of the earlier conversation.

**After the first mockup, run the check** in [`SKILL.md`](../../boxel-design/SKILL.md) (*Check after the first mockup*); no family or direction is declared before it. The bullets below say what to decide, and the brief overrides their defaults.

**Use this verbatim framing for the design itself:**

> Do a design exploration and generate only the above-the-fold view in isolated, framed as such. Write sample content for this use case and fit the elements in there as a design challenge executed by a brand-focused art director of Pentagram, judged by the preeminent taste maker in that field. (Specify who in your thinking, not your final summary.)

Hold the taste-maker in your head as you work. Bierut, Sagmeister, Paula Scher, Khoi Vinh, Massimo Vignelli, Mark Boulton — whoever fits the brief. The internal critic raises the bar; do NOT name them in your code or commit messages.

Every control the mockup draws works in the first build the cheapest way the host offers, or is not drawn ([`critical-rules.md`](../../boxel-design/references/critical-rules.md) → *First-shot designs are clickable*).

### Brand-guided imagery during mockup (not as a late asset fill)

Generated images belong in the mockup pass, not after. The Brand Guide, card copy, template composition, and Stage 0 sample data are the prompt for the image model — feed all of them in so the photo matches the surrounding type, palette, and voice. Late-stage "find a stock photo that fits" produces hero images that fight the design.

Concrete pattern:

```
brand DNA (palette, voice, reference vocabulary)
+ this CardDef's role (Project / Style / Material)
+ this instance's data (Beaumont Kitchen, 1924 Craftsman, white oak, Inset Shaker)
+ the composition slot (4:3 hero, lower-left scrim, no people, raking morning light)
→ image-gen prompt
```

For NBJ specifically, prompts for kitchen heroes included palette tokens (paper-tone background, oak browns, no high contrast), composition constraint (lower-third negative space for headline overlay), and visual reference (Made Thought monograph aesthetic). Generic prompts ("Inset Shaker kitchen") produced generic photos.

**What "designed" looks like in the mockup — non-negotiables:**

- **Schema rich enough to compose with.** A card with 3-4 thin fields will look thin no matter the layout. If the design needs `cuisine`, `subtitle`, `rating`, `reviews`, `author`, `keyIngredient`, `difficulty`, `calories`, `description`, `imageUrl` — add them. Don't be precious about schema size.
- **Real, evocative sample content.** Records are invented freely and realistically, but never copy that claims something about the user's real business ([`critical-rules.md`](../../boxel-design/references/critical-rules.md) → *Never invent proof*). Write in the voice of the publication you're emulating (Bon Appétit, The New York Times, Apartamento, Pitchfork). The instance JSON is part of the design.
- **Hardcoded values everywhere.** `#fdfbf7`, `'Lyon Display', 'Garamond Premier Pro', serif`, `2.125rem`, `letter-spacing: 0.22em`. Real choices, no `var(--*)`, no theme tokens, no calc against tokens.
- **Typography pairing.** Two families with clear roles. Serif body + sans micro-labels is one option. Mono numerals + serif body is another. Two-sans-weights is a third. Pick deliberately.
- **Weight rhythm.** Let the brief set the weight pattern, with visible contrast between the display role and the labels. Uniform 500-600 reads as UI in every family except Soft and organic, which sets its display at 500-600 on purpose.
- **Accent discipline.** Let the brief set the colour strategy, and give every accent a named role. Under Restrained editorial that is one accent in at most two places (a brand color, a category tag, an action), with everything else neutral.
- **Letter-spacing on micro-labels.** `0.05em` to `0.22em` on uppercase eyebrows. Untracked uppercase reads cheap.
- **Editorial micro-objects.** Eyebrow + rules. Author avatar with initial. Star rating with fill states. Drop cap. Fold cue. Stats slab framed by `border-top` / `border-bottom` rather than enclosed in a box. Pick 2-3 of these moves; don't apply all of them. Each one is a template element like any other: it goes through the component search first, and where the search returns a Pret UI component for it, the move is that component, styled, not markup you draw yourself.
- **Media is featured.** If the card has imagery (hero, cover, headshot), it appears at scale. Don't hide it in a corner.

**Self-critique before declaring done.** Imagine your taste-maker looking at the rendered card:

1. Does the typography pair on purpose, or default to one sans?
2. Does the weight pattern fit the brief, with contrast between display and labels?
3. Do the micro-labels have letter-spacing?
4. Does the colour use fit the brief, with every accent in a named role?
5. Is the schema rich enough that there's something to compose with?
6. Is the sample content evocative, or "Lorem ipsum / Untitled Project"?
7. Does the hero media (if any) get real real estate?
8. Are there 2-3 editorial micro-objects, or is it a flat grid of pills?
9. Would this fit in a magazine spread? In a Linear blog post? In an Apple keynote slide?
10. If you removed the data, would the visual identity survive?

If any answer is "no", iterate before stage 3.

**Push the mockup to the realm so it can be reviewed visually,** with the Theme already linked from every instance.

---

## Stage 3 — Refine in the theme

The mockup already reads the Theme, so refining is a change to the Theme card, not to the template: a colour or font that looks wrong is changed there, and every card follows.

- Before you call the build done, search the `<style>` blocks of every `.gts` you wrote for `#`, `rgb`, `hsl`, `oklch` and named colours such as `white` or `black` (the build check's item 13 lists the allowed exceptions). Each hit moves into the theme under its contract role and the template uses the token: `var(--foreground)`, `var(--background)`, `var(--accent)` and so on.
- A `font-family` written in a template → `var(--boxel-heading-font-family)` and friends; if it sat on an `h1`, delete the declaration — `CardContainer` already gives `h1`/`h2`/`h3` their roles, the root the body role, and `small` the caption role (see the contract reference)
- A `letter-spacing: 0.22em` on an eyebrow → `var(--boxel-eyebrow-letter-spacing)`
- A `box-shadow` → the nearest `var(--shadow-sm)` … `var(--shadow-xl)`; a shadow is never inline, because its colour is a literal

**Do not add what `CardContainer` already provides.** The host wraps every render in a themed container that sets, on the root, `background-color: var(--background)`, `color: var(--foreground)`, and the whole `body` typography role (family, size, weight, line-height, letter-spacing), and via `@layer reset` gives `h1` the `heading` role, `h2` `sectionHeading`, `h3` `subheading`, `small` the `caption` role, `h4`–`h6` the body size, and zero margins to headings and `p`. Once your theme carries those values, do not add the matching declarations to the template — not as tokens, not as literals. Write a declaration only where the design deviates — an `h2` that should read as the `heading` role, a `span` styled as an eyebrow, a `fitted` root that switches to `--card` / `--card-foreground`. Full list: `boxel-ui-guidelines/references/theme-token-contract.md`, "What CardContainer already applies".

**Rule of two, for sizes and spacing:** if a value appears once, leave it inline; if it appears twice or more, it belongs in a theme field. A colour is never inline: it is always a theme token. A value with no contract role is either inlined or, if the design truly needs it as a variable, a reason to use `BrandGuide` and its `customCssVariables`.

Every instance links the Theme (`cardInfo.theme`), or its card type computes `cardTheme`. Push the updated `.gts` and the instance JSON.

---

## Stage 4 — Derive fitted + embedded

Now you have the design language (in the theme) and the flagship layout (in isolated). Derive the constrained formats from the visual identity.

**Critical — every format leaves outer chrome to the host.** Read `boxel-ui-guidelines/references/delegated-render-control.md` ("The flip side — what the CHILD card MUST NOT do"). The host wraps every format with a CardContainer that provides `border-radius`, `border`, `box-shadow`, `overflow: hidden`. The child format must NOT decorate its outermost element with these — the parent and host own the box boundaries; the child owns what's inside it.

This rule is what lets a parent (like the Row & Rail Programme showcase) embed your card and override the chrome to match its design language. If your `isolated` adds `border-radius: 8px` to its outer `<article>`, it fights every parent that tries to override.

The per-format table of what is and is not allowed on the outermost element, the compound-field exception, and the self-check live in that reference ("Per format — what's safe and what isn't on the outermost element"). Two consequences for this stage: `CardContainer` already paints the theme's background/foreground pair and body type role, so a root declares neither unless deviating; and a brand-specific outer treatment (sharp corners, a custom border) goes on the Theme card as `--radius`, `--background`, `--border`, where every linked card inherits it.

**Fitted — start from `<FittedCard>` for standard compositions.** For standard compositions (image + eyebrow + title + subtitle + meta + footer + badges), use the `FittedCard` component from `@cardstack/boxel-ui/components` and carry the design identity through its `--fc-*` variables and slot content — see the "Prefer `<FittedCard>`" section of `container-query-fitted-layout.md`. When the design calls for a special fitted template (barcode ticket stub, terminal ticker, boarding pass, magazine spread — the kind in that guide's File Inventory), skip `FittedCard` and hand-roll per the guide.

**Fitted — the one rule that's actually a rule: FEATURE THE MEDIA.**

If the card has a hero image, illustration, brand mark, or generated graphic, the fitted view leads with it. The thumbnail-sidebar / magazine-spread / stacked-with-hero patterns all qualify — what disqualifies is hiding the media under metadata. Container queries are FINE if you need them to switch layout modes (e.g., featured-image vs. text-only at different widths), but you can also just write three sub-templates by hand — whichever is clearer for THIS card.

Layout latitude in fitted:
- Keep the typography pairing from isolated (same `var(--font-*)` references)
- Keep the colour strategy (under Restrained editorial: one color, ≤2 places)
- Keep one editorial micro-object if it scales (eyebrow with tracking does; drop cap doesn't)
- Drop the schema-rich content; show only the 3-4 fields that survive at 200×200

**Before declaring fitted done, walk all 16 named sizes.** The host previews fitted at 16 specific size boxes (3 badges + 5 strips + 5 tiles + 3 cards). A fitted layout that nails one size and breaks at another isn't done. The full table — Small/Medium/Large Badge, Single/Double/Triple/Double-Wide/Triple-Wide Strip, Small/Regular/CardsGrid/Tall/Large Tile, Compact/Full/Expanded Card — and the per-cell verification checklist live in [`fitted-formats.md`](fitted-formats.md). Use the live app's format preview to walk them visually.

**Embedded — compressed isolated.**

Same fonts, same accents, ~half the content. Usually one hero image at a square crop, headline at the embedded-size in the same family, one line of supporting copy, one meta line. The "embedded card chip" look — but with the identity intact.

**Atom — optional.**

A single line, maybe with a chip. Use atom format when the card appears inline in prose ("attending [Event]"). Don't author atom unless your card is genuinely referenced inline. When you do, keep the atom content as raw inline text + maybe one icon — pad and frame via the parent's chip span using `@displayContainer={{false}}` (see delegated-render-control.md).

**Edit** — usually leave to host default unless your design truly demands a custom form layout.

Push each format.

---

## After stage 4 — baseline motion

This section is the one place the baseline is defined; other files point here. Whenever a route goes on to a design build — an app, a card family or a page — (straight from the request, from a `domain-interview` brief, or from a brief or design the user already has), the build ships this baseline in its first version, unasked. Leave it out only when the user asked for no motion (in the conversation, or recorded in the brief's `spec`), or for a single card, unless the user asks for motion. A user who asked for calm or minimal motion (about the motion itself; a calm look or feel is not such an ask) gets the baseline at its quietest: the entrance and hover and press, no stagger. Read [`card-motion`](../../card-motion/SKILL.md) before writing it, plus only the references for the rows you use: it says which pattern does each job, what a realm can import, and the Glimmer rules that silently stop motion.

| Where | Baseline | card-motion pattern |
|---|---|---|
| The Home and each `isolated` view | The main content enters once on first load | `{{motion}}`: [element.md](../../card-motion/references/element.md) |
| A list or grid in the Home / `isolated` | Its items arrive one after another on first load; only the first ten or so are staggered and the rest arrive with the tenth. The parent that owns the list staggers it | variants with `staggerChildren`, or `stagger`: [element.md](../../card-motion/references/element.md) |
| Every interactive element: buttons, links styled as buttons or CTAs, clickable tiles, cards and rows, icon buttons | A visible response to hover and to press, and `:focus-visible` gets the same affordance as hover; rows respond without moving (a tint) | `whileHover` / `whileTap`, or CSS `:hover` / `:active` with `transition: transform`, gated by `@media (hover: hover)`; either is fine |
| Anything the user filters, sorts, adds or removes | Items move instead of jumping, keyed so each item keeps its identity; a removed item leaves | `layout='position'` when the item's size doesn't change: [layout.md](../../card-motion/references/layout.md); `<Presence>` + `exit`: [presence.md](../../card-motion/references/presence.md) |

The rows fix the jobs, not the look. Distance, duration, easing, overshoot and the hover treatment follow the build's look and its signature treatment ([`signature-treatments.md`](../../boxel-design/references/signature-treatments.md)): a playful build can overshoot and bounce, a brutalist one can cut hard with no easing, an editorial one can drift slowly. Only a build whose look says nothing about motion takes the fallback: the entrance fades in from 12px below over about 0.35s with no overshoot, items stagger about 0.04s apart, hover lifts 2px, press scales to about 0.97. The same gentle fade-up on every build is the kind of default [`critical-rules.md`](../../boxel-design/references/critical-rules.md) rejects.

Apply each row only where its surface exists: no list, no stagger; nothing rearranges, no layout row. Every row that applies is required, not a menu: a build with an entrance but no hover and press on its CTAs is not done.

- **Transform and opacity only.** Never tween width, height, top or left; geometry changes go through layout motion.
- **Visible without motion.** If the motion never runs, the content is still there in its final place and opacity. Captures wait for motion to settle. Reduced motion stays on card-motion's default, and a CSS hover or press transition needs its own `@media (prefers-reduced-motion: reduce)` rule.
- **The prerender ships the final state.** Host mode paints the prerendered `isolated` HTML before the card hydrates, and the prerender does not wait for motion, so an entrance's start state (`initial=(to opacity=0 …)`) is serialized as inline `opacity: 0` and every published Home opens blank. Skip the start state in a prerender: give `initial` from a getter that returns `false` when `isLiveRender()` (from `@cardstack/base/render-context`) is false. It is read per render, never at module scope. The other way out is a CSS keyframe entrance whose resting state is the final one. The same applies to every staggered item.
- **Once, not on every render.** The entrance and stagger play on first load only, not when field data changes, a search refreshes or a filter runs (that is the layout row's job), and never in `edit`.
- **`fitted` and `embedded` get no entrance of their own,** because they render many instances. At most a hover or press, on an inner element or the parent's wrapper, never on the fitted root (a transform there clips host overlays).
- **Heavier motion is opt-in:** scroll scrub, parallax, drag, a `<Choreo>` scene. Build it only when the user asks for it (the build then records it in the brief's `motion` field), or when it is the build's signature ([`signature-treatments.md`](../../boxel-design/references/signature-treatments.md)).

---

## After stage 4 — build check

When the build is done, run the builder's pass/fail [build check](../../design-review/references/build-check.md) without being asked, fix every failing line, and report what was fixed and what is open, with no score. A scored [`design-review`](../../design-review/SKILL.md) runs only when the user asks for it. Skip the check for a single card, unless the user asks for it.

---

## What NOT to do

- ❌ Use the container-query fitted guide as visual ideation. Design the fitted composition from the mockup first; then implement every `fitted` template with the mandatory CQ mechanics in `container-query-fitted-layout.md`.
- ❌ Write a colour literal (`#hex`, `rgb()`, `hsl()`, `oklch()`) in a card's styles. Colours live in the theme card; templates use `var(--*)`.
- ❌ Add tokens the mockup didn't earn. Theme size should match design complexity.
- ❌ Introduce new design moves in stage 4 that aren't in the theme. Fitted is derived, not re-imagined.
- ❌ Hide the hero media in fitted. Media is the anchor.
- ❌ Use stock photos at fitted sizes — use a focused crop of the hero, or a brand-mark fallback. Stock thumbnails read as Lorem ipsum.
- ❌ Apply ALL the editorial micro-objects in one card. Pick 2-3 that serve the brief.
- ❌ Let the schema thinness force the design thinness. Add fields if the design demands them.
- ❌ Name the taste-maker in your commit messages, code comments, or final summary. Internal critic only.

---

## When to skip the playbook

- Utility cards: lookup tables, internal config, settings or data-only records, and cards whose primary surface is the edit form rather than the read view
- Field types not meant to be rendered on their own (compound fields wrapped by a parent)

For everything else — anything a user will SEE — run the playbook.

---

## Sources to study

Reference points exist for each stage — open one and read it in full before starting the playbook on a new card.

- A standalone, non-Boxel design exercise (direct hex, Inter named, deliberate sizes — built without any skill-tree visual rules) is the cleanest reference for the freedom a mockup should have; here its values go into the Theme.
- A `<FittedCard>`-based slot-fill card family is the canonical reference for what design cohesion across a suite looks like.
- A per-card container-query implementation with editorial typography is the cleanest reference for mockup voice + stage-4 derivation.

Ask the user for a specific URL when you need to study one of these directly — paths vary per workspace.
