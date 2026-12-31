---
name: source-code-editing
description: Use the run-realm-code tool to create and edit source files, search/update cards, transform JSON, capture previews, and run workspace actions inside the Boxel app.
boxel:
  kind: skill
  surface: app
  tools:
    - codeRef:
        module: '@cardstack/boxel-host/tools/run-realm-code'
        name: default
---

# Source Code Editing (`run-realm-code`)

Use the `run-realm-code` tool for every source-file creation or edit in the Boxel app. Do not emit file edits as prose.

## QuickJS Sandbox Invariants

- The script is the body of an async function (`await` and `return` work at top level).
- Only two host globals exist: **`realm`** and **`room`** — never declare a variable with either name.
- Standard JS built-ins (`JSON`, `Math`, `Date`, `RegExp`, `Promise`) work. There is **no** `console`, `print`, `process`, `require`, `import`, `fetch`, `setTimeout`, DOM, or Node API.
- Only the script's `return` value appears in the tool result (as JSON). Always `return` what you need to inspect.
- Limits per call: **20 unique file paths**, **100,000 chars**, **55 seconds** (plus 120s when generating images), and up to **200 atomic `realm.cards.update`** calls.
- Always read existing files with `realm.fs.readText(path)` first; prefer `realm.fs.replace` for code edits and `realm.cards.update` for card attribute updates.
- Escape backslashes (`\\`), backticks (`\``), and `${` (`\${`) when embedding `.gts` or BXL inside JS template literals.
- End a build script with `return { show: 'Type/id' };` to display the created card.

## Canonical snippets

```js
const src = await realm.fs.readText('person.gts');
await realm.fs.replace('person.gts', oldSnippet, newSnippet);
await realm.fs.writeText('Person/ada.json', JSON.stringify(cardJson, null, 2));
const card = await realm.cards.get('Person/ada');
await realm.cards.update('Person/ada', { status: 'active' }); // attributes only; atomic at script end
const { cards, truncated } = await realm.cards.search({ filter: { on: { module: realm.current.url + 'person', name: 'Person' }, eq: { status: 'active' } }, page: { size: 100, number: 0 } });
await realm.index.invalidate(['Person/ada.json']);
return { show: 'Person/ada' };
```

## API Surface & On-Demand References

| Need | API | Reference |
|---|---|---|
| Read, write, replace, copy, delete files; get/search/update cards; refresh index | `realm.fs.*`, `realm.cards.*`, `realm.index.*` | [`references/fs-cards-and-index.md`](references/fs-cards-and-index.md) |
| Filter, group, sum, or sort JSON arrays fast (BXL worker) | `realm.transform(input, program, opts)` | [`references/transform.md`](references/transform.md) |
| Capture rendered cards/files, inspect attachments, generate/download images | `realm.capture`, `realm.images.generate`, `realm.fs.download` | [`references/capture-and-media.md`](references/capture-and-media.md) |
| Search Specs/cards/files across realms & catalog; ask user multiple-choice questions | `realm.entries.search`, `realm.ask` | [`references/search-and-ask.md`](references/search-and-ask.md) |
| Create/delete workspaces, mount Host URLs, preview/schedule automations, room credits/skills, UI submodes | `realm.workspaces`, `realm.hostURLs`, `realm.automations`, `room.*`, `realm.ui` | [`references/workspaces-automations-ui.md`](references/workspaces-automations-ui.md) |

`run-realm-code` also runs in a workspace the user can only read, such as a catalog. There, reads, lists and captures work, and each write is refused with `You can only read this workspace`. Do not retry a refused write in the same workspace: tell the user, or write to a workspace the user owns.

Keep the script deterministic and narrowly scoped. Do not access browser globals, network services (other than through `realm.fs.download`), credentials, or files outside the given realm (other than through `realm.entries.search` and `realm.capture`). After the tool returns, inspect its result and address any correctness errors with another tool call.
