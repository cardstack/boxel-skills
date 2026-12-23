---
validated: source-proven
---

# organize-recursive-fielddef — Nested FieldDef trees that contain themselves

**What this gives you:** Threaded comments, nested categories, org trees, outlines, and file trees where each node owns children of the same FieldDef type.

**When to use:** A field needs repeatable children that have the exact same schema as the parent node. Common triggers: "comment replies", "subtasks", "folder tree", "outline sections", "nested checklist", "category hierarchy".

**The insight:** A FieldDef can contain itself by name: `containsMany(CommentThread)` inside the class body. Don't write `containsMany(() => CommentThread)`. The arrow form is only for `linksTo` and `linksToMany`, and on a contained field it is rejected (`non-reference-type` in [`card-definition-syntax`](../../../card-definition-syntax/SKILL.md)).

**Recipe shape:**

```ts
export class CommentThread extends FieldDef {
  static displayName = 'Comment Thread';
  @field title = contains(StringField);
  @field body = contains(TextAreaField);
  @field replies = containsMany(CommentThread);
}
```

**Gotchas:**
- A FieldDef can contain itself, or a FieldDef declared above it. One declared below it doesn't exist yet when the class is built, so put the contained class first.
- Include a depth or collapsed-state guard in the rendering component for very deep trees. Recursion is powerful, but unbounded rendering is not.
- Render the plural field with `<@fields.replies @format='embedded' class='replies' />` so Boxel owns persistence and child rendering. The class is forwarded onto the host's plural wrapper, which is already `display: grid`, so `.replies { gap: …; margin-top: …; }` in your scoped style is enough — no `:deep(.containsMany-field)` reach needed.

**Source:** `realms-staging.stack.cards/awalker34/magma-moors/story.gts:93-122`, `BSL-STUDY.md:633-635`.

**See also:** `polymorphic-field-subclass`, `containsmany-sorted-render`, `boxel-ui-guidelines/references/delegated-render-control.md`.
