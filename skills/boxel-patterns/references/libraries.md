# Available Libraries — Where Imports Come From

Boxel cards (`.gts` files) can import from three portable tiers of source. Use this lookup to find the **current** import path for any symbol you need.

> **Naming convention check.** When you see `from '../<libname>'` or `from './<libname>/index.js'`, that's a **realm-bundled library** — the actual code lives inside the realm filesystem next to your card, bundled from upstream source. The specific library catalogue is workspace-specific.

---

## Tier 1 — Boxel base (host-provided)

Imports from the Boxel base realm. Always available, no install.

```ts
// Core API — CardDef, FieldDef, field decorators, Component, contains, linksTo
import {
  CardDef, FieldDef,
  field, contains, containsMany, linksTo, linksToMany,
  Component, Box,
} from '@cardstack/base/card-api';

// Built-in field types — each in its own module
import StringField    from '@cardstack/base/string';
import NumberField    from '@cardstack/base/number';
import BooleanField   from '@cardstack/base/boolean';
import DateField      from '@cardstack/base/date';
import DatetimeField  from '@cardstack/base/datetime';
import MarkdownField  from '@cardstack/base/markdown';

// Code reference field (for codeRef-typed values)
import { CodeRefField } from '@cardstack/base/code-ref';
import { AbsoluteCodeRefField } from '@cardstack/base/code-ref';

// Shared state across components
import { sharedState } from '@cardstack/base/shared-state';

// Skill / SkillSet / SkillPlusMarkdown
import { Skill, SkillReference } from '@cardstack/base/skill';
import { SkillPlusMarkdown } from '@cardstack/base/skill-plus';
import { SkillSet } from '@cardstack/base/skill-set';
```

---

## Tier 2 — npm packages (resolved by the host)

Standard Ember / Glimmer ecosystem. No special setup needed.

### `@cardstack/runtime-common` — runtime APIs

```ts
import { getCards, getCard }            from '@cardstack/runtime-common';
import { getField, getFieldIcon }       from '@cardstack/runtime-common';
import { cardDefComputedFields }        from '@cardstack/runtime-common';
import { Command }                      from '@cardstack/runtime-common/commands';
// Preferred result-list surface for new work — build its query with searchEntryWireQueryFromQuery,
// then render via @context.searchResultsComponent.
import { searchEntryWireQueryFromQuery } from '@cardstack/runtime-common';
import type { SearchEntryWireQuery }     from '@cardstack/runtime-common';
```

### `@cardstack/pretui` and `@cardstack/boxel-ui` — UI components, helpers, icons

Controls and display primitives come from Pret UI, one import per component. boxel-ui supplies the components Pret UI has no equivalent for yet (replacement table: `boxel-ui-guidelines/references/use-boxel-ui-components.md`).

```ts
// Pret UI components
import { Button } from '@cardstack/pretui/components/button';
import { Input } from '@cardstack/pretui/components/input';
import { Select } from '@cardstack/pretui/components/select';
import { Chip } from '@cardstack/pretui/components/chip';

// boxel-ui components with no Pret UI equivalent
import {
  CardContainer, FittedCard, Header,
  KanbanPlane, autoPlaceKanban,
  type KanbanColumnConfig, type KanbanPlacement,
} from '@cardstack/boxel-ui/components';

// Helpers (template helpers — used as {{eq ...}}, {{cn ...}}, etc.)
import { eq, cn, gt, gte, lt, lte, not, and, or, multiply, add } from '@cardstack/boxel-ui/helpers';
import { formatDateTime, formatNumber, formatCurrency, formatDuration, formatRelativeTime } from '@cardstack/boxel-ui/helpers';

// Icons (drop into templates as <IconName />)
import IconCheck    from '@cardstack/boxel-ui/icons/check';
import IconArrowUp  from '@cardstack/boxel-ui/icons/arrow-up';
```

Formatter helpers in `@cardstack/boxel-ui/helpers`: `formatDateTime`, `formatNumber`, `formatCurrency`, `currencyFormat` (legacy), `formatRelativeTime`, `formatDuration`, `formatCountdown`, `formatFileSize`, `formatList`, `formatNames`, `formatOrdinal`, `formatPeriod`, `formatAge`, `dayjsFormat` (deprecated). These are the canonical display formatters; older formatter libraries in catalog realms should not be treated as the source of truth.

Kanban helpers in `@cardstack/boxel-ui/components`: `KanbanPlane`, `KanbanDragManager`, `KanbanColumnConfig`, `KanbanPlacement`, `autoPlaceKanban`, `cardsInColumn`, `kanbanColumnCount`, `resolveInsertion`. Use pattern `layout-kanban-drag-drop` for the persisted board data shape and quality checklist.

### `@cardstack/boxel-host` — host-side commands (only available inside the running app)

```ts
import UseAiAssistantCommand    from '@cardstack/boxel-host/tools/ai-assistant';
import SetActiveLLMCommand      from '@cardstack/boxel-host/tools/set-active-llm';
import SwitchSubmodeCommand     from '@cardstack/boxel-host/tools/switch-submode';
import ShowCardCommand          from '@cardstack/boxel-host/tools/show-card';
import {
  SearchCardsByQueryCommand,
  SearchCardsByTypeAndTitleCommand,
} from '@cardstack/boxel-host/tools/search-cards';
import ReadFileForAiAssistantCommand    from '@cardstack/boxel-host/tools/read-file-for-ai-assistant';
import PatchFieldsCommand               from '@cardstack/boxel-host/tools/patch-fields';
import ApplyMarkdownEditCommand         from '@cardstack/boxel-host/tools/apply-markdown-edit';
import CopyCardCommand                  from '@cardstack/boxel-host/tools/copy-card';
import CopySourceCommand                from '@cardstack/boxel-host/tools/copy-source';
import TransformCardsCommand            from '@cardstack/boxel-host/tools/transform-cards';
import UpdateRoomSkillsCommand          from '@cardstack/boxel-host/tools/update-room-skills';
import OpenWorkspaceCommand             from '@cardstack/boxel-host/tools/open-workspace';
import PreviewFormatCommand             from '@cardstack/boxel-host/tools/preview-format';
import UpdateCodePathWithSelectionCommand from '@cardstack/boxel-host/tools/update-code-path-with-selection';
import ReindexRealmCommand              from '@cardstack/boxel-host/tools/reindex-realm';
import FullReindexRealmCommand          from '@cardstack/boxel-host/tools/full-reindex-realm';
import CancelIndexingJobCommand         from '@cardstack/boxel-host/tools/cancel-indexing-job';
import InvalidateRealmIdentifiersCommand from '@cardstack/boxel-host/tools/invalidate-realm-identifiers';
```

The four indexing commands above are for card code. The AI assistant does not have them as tools; it controls indexing with `realm.index.*` in a `run-realm-code` script (see `source-code-editing`).

### Glimmer / Ember primitives

```ts
import GlimmerComponent from '@glimmer/component';
import { tracked }      from '@glimmer/tracking';

import { on }           from '@ember/modifier';
import { fn, hash, array, get, concat } from '@ember/helper';
import { action }       from '@ember/object';
import { htmlSafe }     from '@ember/template';
import { registerDestructor } from '@ember/destroyable';
import { setComponentTemplate } from '@ember/component';
import { precompileTemplate } from '@ember/template-compilation';
```

### Async / Resources / Modifiers

```ts
import { task, restartableTask, dropTask, enqueueTask, keepLatestTask } from 'ember-concurrency';
import { Resource, resource, use } from 'ember-resources';
import { modifier } from 'ember-modifier';
```

### `@cardstack/bxl` — expression language for computed fields

```ts
import { bxl, fx, jq } from '@cardstack/bxl';
```

Nothing needs hosting in the workspace. `` bxl`…` `` is the value of a field's
`computeVia`; `fx` and `jq` tag the source when `bxl(…)` is called with options
or with plain jq. Writing the expressions
themselves — tag choice, what the `derive` profile refuses, aggregation over
linked collections, and the traps that yield a plausible wrong value — is
`bxl-authoring`.

### `glimmer-motion` and `@cardstack/choreo` — animation

```ts
import { motion, Presence, LayoutGroup, spring, to } from 'glimmer-motion';
import { Choreo, beacon } from '@cardstack/choreo';
```

Both are the host's own copies, shared with host UI and every other card.
`motion-dom`, `motion` and `framer-motion` don't resolve in a realm: the
engine's imperative surface (`motionValue`, `animate`, `transformValue`,
`styleEffect`, `frame`) is re-exported from `glimmer-motion`. Choosing the
pattern, the Glimmer rules and the per-card scoping rules are `card-motion`.

### Utility

```ts
import { startCase, kebabCase, debounce, throttle, isEqual } from 'lodash';
```

---

## Tier 4 — ESM CDN imports (for one-off third-party libs)

When you need a library outside the above tiers, import directly from a CDN:

```ts
// esm.run (jsdelivr-backed) — recommended for stable libraries
import * as THREE from 'https://esm.run/three';
import { Chess } from 'https://esm.run/chess.js';
import * as Tone from 'https://esm.run/tone@14';

// esm.sh — alternative
import L from 'https://esm.sh/leaflet@1.9.4';
```

**Trade-off:** No reproducible build — version pinning is by URL. Acceptable for demos and self-contained cards; document the pinned version in a comment.

Audio cards can also reach for the browser's built-in `AudioContext` directly — no library load required. See `integrate-web-audio-synthesis` for the raw-API pattern (drums, tones, UI sound feedback) and `integrate-tone-js-via-cdn` when you outgrow oscillators-and-envelopes.

**Patterns covered:** see `boxel/references/external-libraries.md` for the lifecycle (mount, cleanup, modifier pattern).

---

## Lookup index

| I want to use… | Tier | Import |
|---|---|---|
| `CardDef`, `FieldDef`, `Component` | 1 | `@cardstack/base/card-api` |
| `StringField`, `NumberField`, etc. | 1 | `@cardstack/base/<type>` |
| `getCards`, `Command` | 2 | `@cardstack/runtime-common` |
| `Button`, `Input`, `Select`, `Chip` and other controls | 2 | `@cardstack/pretui/components/<name>` |
| `FittedCard`, `CardContainer`, helpers, icons | 2 | `@cardstack/boxel-ui/{components,helpers,icons/*}` |
| `KanbanPlane`, `KanbanPlacement`, drag/drop board helpers | 2 | `@cardstack/boxel-ui/components` |
| Any host command (`ai-assistant`, `switch-submode`, etc.) | 2 | `@cardstack/boxel-host/tools/<name>` |
| `bxl`, `fx`, `jq` for a `computeVia` formula | 2 | `@cardstack/bxl` |
| `{{motion}}`, `Presence`, `LayoutGroup`, `motionValue`, `animate` | 2 | `glimmer-motion` — see `card-motion` |
| `Choreo`, `beacon` (sequenced scenes) | 2 | `@cardstack/choreo` — see `card-motion` |
| `restartableTask` | 2 | `ember-concurrency` |
| `Resource`, `resource()` | 2 | `ember-resources` |
| `modifier()` | 2 | `ember-modifier` |
| `tracked`, `GlimmerComponent` | 2 | `@glimmer/*` |
| Three.js, chess.js, etc. | 4 | `https://esm.run/<pkg>` |
| Tone.js (music toolkit) | 4 | `https://esm.run/tone@14` (pin major) — see `integrate-tone-js-via-cdn` |
| Raw `AudioContext` (no library) | n/a | Built-in browser API — see `integrate-web-audio-synthesis` |

