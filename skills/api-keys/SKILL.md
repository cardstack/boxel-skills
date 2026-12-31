---
name: api-keys
description: 'Use when a card, automation, or assistant needs a user or shared API key, OAuth connection, or key approval — covers `open-secure-window`, `@context.keyReadiness`, `list-waiting-automation-approvals`, `credential-rejected`, and rate/budget refusals.'
boxel:
  kind: skill
  tools:
    - codeRef:
        module: "@cardstack/boxel-host/tools/open-secure-window"
        name: default
    - codeRef:
        module: "@cardstack/boxel-host/tools/list-waiting-automation-approvals"
        name: default
---

# Getting a key from the user

A user's API key is typed in exactly one place: **Boxel's secure window**, a
popup whose address bar shows Boxel's secure address (`secure.boxel.ai` in
production). Never in the app page, a card, a field, a form, a file or the
chat. Card code runs in the app page and can read everything there, so a key
typed anywhere else is exposed to every card the user opens. A card can draw
a look-alike form; it can't forge another window's address bar.

So there is one way to start key entry, used by cards, the app and the AI
assistant alike: the **`open-secure-window`** host tool. It opens the window
on the right page, says what the key is for, and gives nothing back but
whether the window opened. The window signs in on its own, stores the key
sealed on the realm server, and closes when the user is done.

## Canonical syntax card

- **Credential slots in `@operation` (`base: 'callApi'`):** write `{{apiKey}}` (workspace-shared key), `{{userKey}}` (caller's personal key), or `{{apiKey:name}}` inside `headers`, `query`, `path`, `json`, or `form`, with optional `keyKind: 'static' | 'oauth' | 'google-service-account'`.
- **Pre-check readiness in a card:** `@context.keyReadiness('opName', @model)` → `'ready' | 'needs-connect' | 'needs-approval' | 'needs-reapproval' | 'needs-admin' | 'needs-sign-in' | 'credential-rejected' | 'rate-limited' | 'over-budget' | undefined`.
- **Open the secure window on click** (one button for the blocked operation; the window approves all operations on the card together):

```ts
import OpenSecureWindowTool from '@cardstack/boxel-host/tools/open-secure-window';

await new OpenSecureWindowTool(toolContext).execute({
  mode: 'approve', // 'enter-key' | 'replace-key' | 'share-key' | 'swap-key' | 'connect' | 'approve' | 'review-changes'
  cardId: this.args.model.id,
  operation: 'forecast',
  reason: 'Weather Station needs your forecast service key',
});
```

## References (load on demand)

- [`references/secure-window-and-cards.md`](references/secure-window-and-cards.md) — `open-secure-window` modes (`enter-key`, `replace-key`, `share-key`, `swap-key`, `connect`, `approve`, `review-changes`), invoking from a card via `@context.toolContext`, and blocked-popup handling.
- [`references/readiness-and-approvals.md`](references/readiness-and-approvals.md) — Pre-checking with `@context.keyReadiness`, approving a card's requests (automations vs. interactive), and batch-approving waiting workspace automations via `list-waiting-automation-approvals`.
- [`references/assistant-limits-and-rejections.md`](references/assistant-limits-and-rejections.md) — Handling `binding-not-approved`, `interactive-use-not-approved`, `credential-rejected`, and key owner rate/budget refusals (`rate-limited`, `over-budget`, `rate-limit-unavailable`).
- [`references/oauth-connections.md`](references/oauth-connections.md) — OAuth clients, `connect` mode, sharing clients into workspaces, and GitHub App vs. OAuth App guidance.
