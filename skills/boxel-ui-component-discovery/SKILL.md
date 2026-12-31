---
name: boxel-ui-component-discovery
description: MANDATORY before writing any UI in a `.gts` template, including a quick fix to an existing card (turning a styled span or div into a button, wiring a dead control, a design-review fix) and the reuse search design-review runs for each gap. Search the catalog for a component Spec and reuse it — Pret UI first, boxel-ui only where Pret UI has no equivalent yet. Fall back to raw HTML only when no matching spec exists, and surface the gap when you do.
boxel:
  kind: skill
  tools:
    - codeRef:
        module: '@cardstack/boxel-host/tools/run-realm-code'
        name: default
---

# Boxel UI Component Discovery

## Mandatory rule

Before you write any UI in a `.gts` template — anything you'd describe
as a UI primitive (button, input, dropdown, modal, tooltip, pill, menu,
accordion, …) — **you must first search the catalog for an existing
component Spec and reuse it.** The catalog holds two component
libraries:

- **Pret UI** — the spec's `ref.module` starts with
  `@cardstack/pretui/`. This is the default for every
  control and display primitive. For the 20 core primitives (`Button`, `Chip`,
  `Avatar`, `Input`, `Textarea`, `Select`, `Switch`, `Checkbox`, `RadioGroup`,
  `SegmentedControl`, `Tabs`, `Prose`, `Dialog`, `Stat`, `Alert`, `EmptyState`,
  `Tooltip`, `AppShell`, `Sidebar`), see the verified one-page cheat sheet in
  [`boxel-ui-guidelines/references/pretui-quick-card.md`](../boxel-ui-guidelines/references/pretui-quick-card.md)
  before running broader catalog searches for specialized structures.
- **boxel-ui** — the spec's `ref.module` is
  `@cardstack/boxel-ui/components`. Use one only when no Pret UI spec
  covers the primitive (layout shells such as `CardContainer` and
  `FittedCard`, `KanbanPlane`, `FilterList`, …).

Tell the two libraries apart by `ref.module`. When both libraries
match, use the Pret UI one. To see which boxel-ui components a Pret UI
component replaces, use the replacement table in
`boxel-ui-guidelines/references/use-boxel-ui-components.md`.

- A matching spec exists → import it via its `ref` and follow
  its documented API (step 3 says where that lives for each library). No raw `<button>`, `<input>`,
  `<textarea>`, `<select>`, `<details>`, etc. Visual styling — even
  unconventional aesthetics — is never a reason to drop down to raw
  HTML. Restyle it in the order of
  [`restyle-component.md`](references/restyle-component.md): theme tokens, documented
  attributes and CSS variables, then (Pret UI only) a CSS rule of your own.
- No spec matches → write minimal idiomatic HTML and record the gap
  where your workflow keeps notes (tell the user, or note it on the
  task you are working), so the gap is visible. Don't invent a
  `@cardstack/pretui/components/…` or `@cardstack/boxel-ui/components`
  import that wasn't in the search results — names not present in the catalog don't exist for your
  purposes.

This rule is intentionally not a fixed HTML→component mapping. The
catalog's inventory changes over time and the search is the source
of truth for what's available and what each component is called.

## A card that only shows its data

A card that only shows its data still has UI elements: a list, a tag,
a number with a label, an empty-list message. The procedure's
component search runs for these as for controls. In the app, search once: one
`run-realm-code` script with a `specType: 'component'` query per
element in the catalog realm `@cardstack/catalog/`, never the Pret UI
realm (step 2), with the script of step 2, which returns each hit's
`writeUp` path. Then read the write-up of each Pret UI component you
chose, all in one run in the Pret UI realm (step 3); elsewhere, see your
surface skill for how to search and read. Then write. This
holds for a new card and for an edit that adds an element to a
template. Before you send the write, check the template, the card's
and each field's: every element the search returned a Pret UI Spec for
uses that component, not a hand-built stand-in, and anything you
hand-build is named in your reply as a gap.

## Procedure

1. **Enumerate first.** Before any search, read the brief and your
   planned template and list every UI primitive it implies — in plain
   language ("button", "dropdown", "tag-style indicator", "expandable
   section") — **and every structure**: app frame, navigation, panel
   layout, KPI or stat, chart, table, empty and loading state. The
   partial-compliance failure mode is "agent finds one match, uses it,
   hand-rolls everything else" — enumerating up front prevents it.
   Dashboards and tools hand-roll their frame when only primitives are
   searched.

   | App type | Search terms (not component names; the catalog decides) |
   |---|---|
   | Dashboard, admin | app shell, sidebar, dashboard grid, stat, chart, data table |
   | Data tool, back-office | data grid, filter set, form layout, split panes |
   | Mobile app | bottom nav, sheet, tabs |
   | Landing page | hero split, cta band |

   Give every structure hit a disposition in the reply: adopted, or
   refused with a reason (for example, on a consumer app: "four
   destinations, so top tabs per `layout-gravity.md`"). On an admin,
   dashboard or back-office surface the sidebar is not optional: it is
   the shell `surface-types.md` sets, so adopt the app shell or name the
   catalog Spec that replaces it.

2. **Query the catalog once, broadly.** Use the catalog realm for the
   environment you are working against — take it from your context if
   one is provided, otherwise list the realms available to your session
   (`npx boxel realm ls` from a CLI session) or ask; do not invent a host.

   ```json
   {
     "filter": {
       "on": { "module": "@cardstack/base/spec", "name": "Spec" },
       "eq": { "specType": "component" }
     }
   }
   ```

   Run the filter through your session's search transport. Write it
   card-rooted (`on`/`type` anchors, bare field names) like every other
   card query — the transport translates it to the search endpoint's
   wire form itself; never hand-write `item.`-prefixed paths.

   - **From a CLI session**, `npx boxel search --realm <catalog-realm-url>
     --query '<filter-json>' --json` returns the full inventory (well
     over 100 specs across both libraries) in one call. Match each item in your enumeration to a result
     by reading `attributes.cardTitle` and `attributes.cardDescription`.
   - **In an assistant room, search in one `run-realm-code` script**
     with `realm.entries.search(query, { realms, scope: 'cards', limit })`.
     This skill declares the `run-realm-code` tool. The sandbox rules
     for the script are in `source-code-editing`. Pass `realms` with only
     the catalog realm: without it, the search also reads every
     workspace the user can read, and a component Spec that a user
     wrote in a workspace is not a catalog component. The catalog realm
     is `@cardstack/catalog/`, or the catalog URL from your context.
     Pret UI's component Specs are in the catalog realm too: the Pret UI
     realm (`@cardstack/pretui/`) holds only their source and write-ups,
     and a Spec search there finds none.
     Run one query per enumerated item, or join the item names with
     `OR` in one `matches` (`"avatar OR badge OR stat"`), all in the
     same script. The
     realm calls of a run go one at a time, also in `Promise.all`, and
     a run has 55 seconds. If a run with many items stops at that
     limit, split the items across two runs. Add
     `{ "matches": "<the item's plain-language name>" }` beside the
     `specType` constraint, and return only what you will use. Each
     entry is `{ url, kind, ref, specType, cardTitle, cardDescription,
     name, readMe }`. The fields are at the top level, not under
     `attributes`, and `readMe` is the full readMe (for a Pret UI spec,
     one import line). An entry does not
     carry the spec's other fields or its links (for example the
     `writeup` link of a Pret UI spec):

     ```js
     const items = ['button', 'text input', 'dropdown', 'modal'];
     const PRETUI = '@cardstack/pretui/';
     const found = {};
     for (const item of items) {
       const { entries, total, truncated, incomplete } =
         await realm.entries.search(
           {
             filter: {
               on: { module: '@cardstack/base/spec', name: 'Spec' },
               every: [{ eq: { specType: 'component' } }, { matches: item }],
             },
           },
           { realms: ['@cardstack/catalog/'], scope: 'cards', limit: 10 },
         );
       found[item] = {
         total,
         truncated,
         incomplete,
         specs: entries.map((e) => {
           const module = (e.ref && e.ref.module) || '';
           return {
             cardTitle: e.cardTitle,
             cardDescription: e.cardDescription,
             ref: e.ref,
             readMe: e.readMe,
             // a Pret UI component: its args are in this file, not in readMe
             writeUp: module.startsWith(PRETUI)
               ? module.slice(PRETUI.length) + '.md'
               : null,
           };
         }),
       };
     }
     return {
       found,
       next: 'Choose a component per element: a Pret UI hit from cardTitle and cardDescription, any other from those and its readMe. Then read the writeUp of each chosen component in one run in the Pret UI realm, before writing the card.',
     };
     ```

     Outside the app, see your surface skill for how to do this.

     Check `total`, `truncated` and `incomplete` for each item before
     you choose. `total` is how many specs match. `truncated` is `true`
     when more specs match than the answer holds; a search returns at
     most 50 entries and does not page. Then the Pret UI spec can be
     one of the specs you did not see, so raise `limit` (at most 50) or
     narrow the query, and search again before you choose a boxel-ui
     spec or declare a gap. `incomplete` is `true` when a realm did not answer;
     search again before you declare a gap. The script above returns
     each spec's `readMe` and, for a Pret UI spec, its `writeUp` path.
     A boxel-ui spec's `readMe` is its API. A Pret UI spec's `readMe` is
     only its import line: a spec with a `writeUp` is used from that
     file, which step 3 reads.
   - **Anywhere else**, see your surface skill for the search it has; the
     query is the same.

   Narrow with `contains` on the title or `matches` (full-text over the
   readMe) if a query is noisy. See `boxel/references/query-systems.md`
   for full query syntax.

3. **Choose, then read the write-ups in one run.**
   - **Choose a Pret UI hit from `cardTitle` and `cardDescription`**, and
     a boxel-ui hit from those and its `readMe`. A hit fits when one of
     them names the element you need. You do not need a Pret UI
     component's args to choose it. When you are unsure that a Pret UI hit fits, read its
     write-up: it opens with "What it is", which says when to use the
     component and when not to.
   - **Your reply after the search starts with the choice**, before
     anything about the card or its Theme: one line per element, naming
     the component you will use, or "none found". The same reply makes
     the write-up run.
   - **Pret UI: read the write-up of every component you chose, all in
     one run.** A Pret UI spec (its `ref.module` starts with
     `@cardstack/pretui/`) has only an import line in its `readMe`. Its
     args are in its write-up, under "The contract", what the caller
     must pass for accessibility under "Accessibility", and its
     `--pretui-*` variables under "Theming". The path is the
     search result's `writeUp`: `ref.module` without
     `@cardstack/pretui/`, plus `.md`. The write-ups are files in the
     Pret UI realm, so this run sets the tool's `realm` argument to that
     realm's `https://` URL. The URL is in your context: under "Realm
     prefixes", the `@cardstack/pretui/ = <URL>` line. Copy it; do
     not build one from your workspace's URL. A run in your own
     workspace cannot read these files. A run can read a realm that the
     user can only read, and reads at most 20 files.

     ```js
     // run-realm-code with realm: '<the https:// URL listed for @cardstack/pretui/ under Realm prefixes>'
     const paths = ['<writeUp of the first component you chose>', '<writeUp of the second>'];
     // background only; every other section (the contract, accessibility, theming) is kept
     const BACKGROUND = /^## (Prior art|React ecosystem)\b/;
     const writeUps = {};
     for (const p of paths) {
       try {
         const text = await realm.fs.readText(p);
         writeUps[p] = text
           .split(/\n(?=## )/)
           .filter((section) => !BACKGROUND.test(section))
           .join('\n');
       } catch (e) {
         writeUps[p] = { error: String(e.message || e) };
       }
     }
     return writeUps;
     ```

     Outside the app, see your surface skill for how to do this.

     When a path answers `File not found` and the error names your
     workspace's URL, the run was in your workspace: run it again with
     `realm` set as above. When it names the Pret UI realm, list the
     write-ups there, filtered by a word from the component's name, and
     read the one that matches:
     `(await realm.fs.list('components')).map((e) => e.name).filter((n) => n.endsWith('.md') && n.includes('<word>'))`.
     Never return the whole listing: the folder holds over a thousand
     entries. When the run itself is refused, check the
     URL against "Realm prefixes" and run it once more. If that fails
     too, use the component anyway, with the args its `cardTitle`,
     `cardDescription` and import line make clear, and tell the user
     which write-up you could not read.
   - **Skip this run** only when you chose no Pret UI component, when
     every write-up you need is already in this conversation, or when the
     change only restyles a component the card already uses
     ([`restyle-component.md`](references/restyle-component.md)).
   - **boxel-ui:** the `readMe` has the Import line, the API
     table (arg / type / required / default / options / description),
     an example snippet, and CSS variables. It comes in the search
     entry; no second read is needed.

   A Pret UI component that fits is used. Not having read its write-up
   is a reason to read it, never a reason to hand-build the element.

4. **Use the components.** Translate each `ref` to an
   import line directly (the readMe gives you the exact statement).
   Use each Pret UI component with the args its write-up's contract
   lists, and each boxel-ui component with the args in its API table. Never carry boxel-ui arg names (`@kind`,
   `@as`, `@size='extra-small'`) onto a Pret UI component. Required args must be
   present; defaults are listed for every optional arg.

## A component that does not fit the app's look

The component supplies behaviour and accessibility; the app's theme and Look supply the style. Restyle through its theme tokens, documented attributes and CSS variables, then, for a Pret UI component, a CSS rule of your own, judged from a capture. The steps: [`restyle-component.md`](references/restyle-component.md).

## Self-audit before finishing

Re-read your finished template. For each interactive or form-shaped
HTML element it contains, and each display element (a tag or pill, a
stat, a done mark, an empty state), ask: would I have searched the catalog for
this if I were writing it from scratch? If yes, did I? Replace any raw
HTML primitive that has a spec'd equivalent, and any boxel-ui component
that has a Pret UI replacement, re-run lint/parse, and
only then call it done. Raw `<input>` / `<select>` / `<details>` lint
and parse clean — only this audit catches them. For each Pret UI
component in the template, ask: is its write-up in this conversation,
and does every arg I passed appear in its contract?

## Related

- `catalog-reuse` — the general form of this discipline: search the
  catalog for an existing card, field, command, app, or asset before
  building one. This skill is the specialized front-end for UI
  primitives in a `.gts` template; reach for it whenever the task is
  writing template UI.
