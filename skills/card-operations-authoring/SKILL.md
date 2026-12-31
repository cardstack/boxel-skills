---
name: card-operations-authoring
description: 'Use when declaring or invoking declarative `@operation` actions on a CardDef (`transform`, `create`, `callApi` with credential slots, `appendContainsMany`, `atomic()`, `@context.canInvoke`) or diagnosing lowering and policy refusals.'
boxel:
  kind: skill
---

# Authoring card operations

An operation is a named action on a card — "escalate this event", "record
vitals", "request a consult" — declared by the author as **plain data** rather
than as JavaScript. The realm reads the declaration out of its definition cache
and carries it out itself, so no code from the card's module runs on the write
path.

```ts
import StringField from '@cardstack/base/string';
import {
  actor,
  operation,
  params,
  type OperationDeclaration,
} from '@cardstack/base/operations';

export class ExternalReport extends CardDef {
  @field comments = containsMany(CommentField);

  @operation static addComment = {
    base: 'transform',
    params: { body: StringField },
    append: {
      to: 'comments',
      value: { body: params('body'), postedBy: actor() },
    },
  } satisfies OperationDeclaration;
}
```

```ts
await operations(report).addComment({ body: 'Reviewed.' });
```

Keep `satisfies OperationDeclaration` in author code. It type-checks the
declaration in place and preserves the literal types (`base: 'transform'` rather
than `base: string`) that the payload and bucket types read. Without it the
declaration is invisible to those types and the payload goes unchecked.

## 1. When an operation is the right tool

| You want                                                | Reach for                                      |
| ------------------------------------------------------- | ---------------------------------------------- |
| A user edits a field in the card's own editor            | A plain field — no operation                   |
| A value derived from other fields on the same card       | `computeVia` — no operation                    |
| A named action that writes the card, invocable from a template, another card, or an agent | **An operation**        |
| Several cards changed all-or-nothing                     | **An operation** inside `atomic()`             |
| A request to an outside API that needs no key of the user's or the realm's | **A `callApi` operation** (§2) |
| A request to an outside API with the user's or the realm's key | **A `callApi` operation with a slot**, sent by an automation's run ([`automation-authoring`](../automation-authoring/SKILL.md)), or from the card when its key's owner approves interactive use ([`api-integrations`](../api-integrations/SKILL.md)) |
| Work that needs an LLM, host services, or logic around a fetch | A command — operations run no author JavaScript |

The dividing line is that an operation is *data the realm executes*. That buys
concurrency safety an author cannot write by hand — two callers titrating the
same dose compose rather than overwrite — and costs the ability to run arbitrary
code. A request to an outside service is the one kind of network access an
operation has: the card declares it as data and the realm server sends it. A
model call, a host service, or code around a fetch is a command.

**No card code reaches a key the user or the realm holds.** A `callApi`
credential slot is filled by the realm server, from an approval its key's
owner gave in the secure window (§2), and the free-form proxy
(`SendRequestViaProxyCommand`) never fills one. Never put a key in card code.

## References (load on demand)

Read only the reference matching your step:

- [`references/declaring-operations.md`](references/declaring-operations.md) — Full `@operation` schema: base operations (`transform`, `create`, `read`, `callApi`, `appendLine`, `appendContainsMany`), `params`, typed references, `bxl` escape hatch, `allowCreationPath`, and `callApi` credential slots (§2).
- [`references/invoking-operations.md`](references/invoking-operations.md) — Calling `operations(card)` and `atomic()`, `skipIndexWait`, hiding unavailable UI with `@context.canInvoke` / `_capabilities`, handling `OperationsError`, and batch policy semantics (§3).
- [`references/lowering-refusals-and-access.md`](references/lowering-refusals-and-access.md) — What lowering refuses, caller refusal codes, `nonGrantable` / access posture, and a complete worked reference (§4–7).
