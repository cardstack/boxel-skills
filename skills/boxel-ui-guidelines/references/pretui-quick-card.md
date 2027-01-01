# Pret UI Quick Card (Top 20 Primitives)

Use `@cardstack/pretui/components/*` as the default for controls, status indicators, and layout chrome. Every component below is layered CSS, Theme Contract compliant (light + dark), and passes `...attributes` onto its root element.

> **Always use named imports — NEVER default imports:**
> ```ts
> // ✓ Correct
> import { Button } from '@cardstack/pretui/components/button';
> import { Chip } from '@cardstack/pretui/components/chip';
> // ✗ WRONG — Pret UI modules have NO default export; this compiles but renders a blank card!
> // import Chip from '@cardstack/pretui/components/chip';
> ```

For specialized structures or components not listed here (charts, data grids, calendars, kanban, filter sets), run the catalog component Spec search in [`boxel-ui-component-discovery`](../../boxel-ui-component-discovery/SKILL.md).

## Core Controls & Inputs

| Component | Import | Key Arguments |
|---|---|---|
| `Button` | `@cardstack/pretui/components/button` | `@tone` (`neutral`/`primary`/`info`/`success`/`warning`/`danger`/`attention`), `@appearance` (`accent`/`filled`/`outlined`/`raised`/`filled-outlined`/`plain`/`link`), `@size` (`xs`/`s`/`m`/`l`/`xl`), `@shape` (`rounded`/`pill`/`square`), `@busy`, `@disabled`, `@href` |
| `Input` | `@cardstack/pretui/components/input` | `@value`, `@placeholder`, `@type`, `@onInput`, `@invalid`, `@disabled`, `@helperText`, `@errorMessage`, `@required` |
| `Textarea` | `@cardstack/pretui/components/textarea` | `@value`, `@placeholder`, `@onInput`, `@invalid`, `@disabled`, `@helperText`, `@errorMessage`, `@required` |
| `Select` | `@cardstack/pretui/components/select` | `@options` (`{ value, label, meta?, glyph?, disabled? }[]` or `{ label, options }[]`), `@value` / `@defaultValue`, `@onValueChange`, `@placeholder`, `@searchEnabled`, `@display` (`full`/`icon`), `@disabled`, `@invalid` |
| `Switch` | `@cardstack/pretui/components/switch` | `@checked` / `@defaultChecked`, `@onCheckedChange`, `@label`, `@size`, `@disabled` |
| `Checkbox` | `@cardstack/pretui/components/checkbox` | `@label`, `@checked` / `@defaultChecked`, `@onCheckedChange`, `@indeterminate`, `@disabled`, `@invalid` |
| `RadioGroup` | `@cardstack/pretui/components/radio-group` | `@options` (`{ value, label, description?, disabled? }[]`), `@value` / `@defaultValue`, `@onValueChange`, `@label`, `@disabled` |
| `SegmentedControl` | `@cardstack/pretui/components/segmented-control` | `@options` (`{ value, label, icon?, disabled? }[]`), `@value` / `@defaultValue`, `@onValueChange`, `@display` (`text`/`selected-text`/`icon`), `@appearance` (`filled`/`plain`), `@label` |

## Display, Feedback & Navigation

| Component | Import | Key Arguments / Blocks |
|---|---|---|
| `Chip` | `@cardstack/pretui/components/chip` | `@label`, `@tone`, `@hue` (CSS var like `var(--info)`), `@appearance` (`outlined`/`soft`/`solid`/`plain`), `@dot` (default `true`), `<:default>` |
| `Badge` | `@cardstack/pretui/components/badge` | `@count`, `@max` (99), `@dot`, `@tone` (`danger`), `@placement`, `<:default>` |
| `Avatar` | `@cardstack/pretui/components/avatar` | `@name` (required), `@src`, `@hue`, `@size` (default `24`), `@shape` (`circle`/`rounded`/`square`) |
| `Stat` | `@cardstack/pretui/components/stat` | `@label`, `@value`, `@tone`, `@delta`, `@style`, `@currency`, `@placeholder` |
| `Alert` | `@cardstack/pretui/components/alert` | `@tone` (`info`/`success`/`warning`/`danger`), `@title`, `<:default>`, `<:action>` |
| `EmptyState` | `@cardstack/pretui/components/empty-state` | `@title` (required), `@message`, `@size`, `<:default>`, `<:action>` |
| `Prose` | `@cardstack/pretui/components/prose` | `<:default>` — wrap `<@fields.body />` Markdown fields for clean readable typography |
| `Tabs` | `@cardstack/pretui/components/tabs` | `@options` (`{ value, label, count?, disabled? }[]`), `@value` / `@defaultValue`, `@onValueChange`, `@orientation`, `<:default as |value active|>` |
| `Dialog` | `@cardstack/pretui/components/dialog` | `@open` / `@defaultOpen`, `@onClose`, `@onOpenChange`, `@size` (`s`/`m`/`l`), `<:title>`, `<:default>`, `<:footer>` |
| `Tooltip` / `TooltipGroup` | `@cardstack/pretui/components/tooltip` | `@content` (required), `@side` (`top`/`bottom`/`left`/`right`), `@group`, `@labels` |

## Layout Shells

| Component | Import | Key Arguments / Blocks |
|---|---|---|
| `AppShell` | `@cardstack/pretui/components/app-shell` | `@preset`, `@navWidth`, `@asideWidth`, `@maxWidth`, `@stickyMasthead`, `@divided`, `<:masthead>`, `<:subhead>`, `<:navigation>`, `<:default>`, `<:aside>`, `<:footer>` |
| `Sidebar` | `@cardstack/pretui/components/sidebar` | `Sidebar`, `SidebarTrigger`, `SidebarGroup`, `SidebarItem`; `@open`, `@collapsible` (`rail`/`offcanvas`/`none`), `@width`, `<:header>`, `<:nav>`, `<:footer>`, `<:default>` |
| `FittedCard` *(boxel-ui)* | `@cardstack/boxel-ui/components` | Standard responsive `static fitted` tile shell: `<:eyebrow>`, `<:title>`, `<:subtitle>`, `<:meta>`, `<:footer>` |

## Usage Rules

1. **Controlled vs. uncontrolled:** `Select`, `Switch`, `Checkbox`, `RadioGroup`, `SegmentedControl`, `Tabs`, and `Dialog` all share the same contract — pass `@value`/`@checked`/`@open` + `@on*Change` to own state, or `@default*` to let the component own it.
2. **Use `@tone` × `@appearance` × `@size`** on `Button` and `Chip` — never deprecated `@variant` or boxel-ui `@kind`.
3. **Never write raw `<button>` or styled `<span>` mock buttons** when `Button` or `Chip` fits.
4. **Check full write-ups** in the Pret UI realm when using advanced props (grouped options, custom CSS variables, keyboard shortcuts, or compound slots).
