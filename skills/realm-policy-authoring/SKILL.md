---
name: realm-policy-authoring
description: 'Use when writing, linking, or debugging a realm policy, or when someone asks to share a workspace or give a person access — "share my workspace with Alex", "give her read-only access", "let him edit my cards", "invite a collaborator", "only Sam can approve", "who can see my workspace", "let teachers read their own classrooms", "let anyone signed in create a ticket", "only the posts under blog/", "why does this grant admit nobody", "point this realm at a policy", "anyone may read", "a public form", "why was this caller refused", "should I grant update", "is snapshot ok here". The reference for a `RealmPolicy` card: rules and grants, path-scoped grants, the create lane and where a created card lands, file and source-read grants, `where` in the `policy` BXL profile, which `query` grants compile to a search filter, `snapshot: true`, every issue code, `validate` and `explain`, anonymous callers and rate limits, the refusals a caller sees, and the judgment calls. Activates on `RealmPolicy`, `PolicyRule`, `OperationGrant`, `"policy"` in `realm.json`, `where`, `paths`, `PathSpecifierField`, `actor()`, `nonGrantable`, `readSource`, `operation-not-permitted`, `policy-not-filterable`, `module-not-granted`, `partial-match`, `unsnapshotted-policy-read`, `invalid-paths`, `grant-paths-outside-rule`, `grant-misses-declared-directory`, `outside-paths`, `boxel:creationPath`, `allowCreationPath`, `explain`, `explainDraft`, `explainUnstored`, `depends-on-card`, `policy-not-in-force`, `actingUser`, `blocklist`, `rateLimitRequests`, `rate-limited`, "An app connected with OAuth may not change".'
boxel:
  kind: skill
---

# Authoring a realm policy

A realm's permissions say who may read it and who may write it, realm-wide. A
**policy** lets a caller those permissions turn away do particular things to
particular cards: a teacher with no permission on the school's realm may read
the classrooms that list them as a teacher, and rename those classrooms, and
nothing else.

A policy is a card. The realm's `realm.json` names it, and its rules grant
operations on card types, each grant optionally conditioned on a BXL predicate
over the card:

```json
{
  "data": {
    "type": "card",
    "attributes": {
      "rules": [
        {
          "targetType": {
            "module": "https://school.example/education/classroom",
            "name": "Classroom"
          },
          "grants": [
            { "operation": "read", "where": ".teacherIds | any(. == actor())" },
            { "operation": "rename", "where": ".teacherIds | any(. == actor())" },
            { "operation": "query", "where": ".teacherIds | any(. == actor())" }
          ]
        }
      ]
    },
    "meta": {
      "adoptsFrom": {
        "module": "@cardstack/catalog/realm-policy/realm-policy",
        "name": "RealmPolicy"
      }
    }
  }
}
```

Most of what goes wrong with a policy does not throw. A grant the realm cannot
apply is recorded as an issue and left out, and the rest of the policy applies
without it, so the symptom is a caller who is refused for no visible reason.
Check the policy's issues (§9) after every edit.

The operations a grant names are the ones `card-operations-authoring` covers:
the base operations every card carries and the named ones a card type
declares.

## What a policy does not do

Read these before relying on a policy for anything that matters. Each is
deliberate, and each is the kind a reader learns about only when it bites.

- **It only widens.** Nothing in a policy takes away what the realm's
  permissions grant. A realm reader reads every card and a realm writer writes
  every card, whatever the policy says (§3).
- **Any writer of the realm controls it.** The pointer is a field on
  `realm.json`, which realm write (not owner) can change, and it may name a
  policy card in a realm the writer can't read (§1).
- **Search is not a prompt revocation boundary.** A direct read judges the card
  as stored and refuses on the next request. A search answers from the index and
  keeps listing the card until it is reindexed. To revoke urgently, change what
  the grant reads on the card: a direct read refuses at once, and a search once
  the card is reindexed. A policy-card edit reaches both only once the policy
  card is reindexed (§3, §7).
- **A `snapshot: true` predicate is a window.** It decides on indexed values,
  so taking someone off a roster a computed value reads from doesn't revoke
  them until the card is reindexed (§8, §14).
- **A write is judged on the card before it.** A grant that admits a caller
  because of a field doesn't stop that caller writing the field (§11, §14).
- **A grant reaches what the card carries.** Linked cards, query-backed
  results, rendered formats and computed values derived from other cards come
  with a granted card, whether or not anything grants them (§3, §9).
- **A path is not a boundary for linked cards.** A `read` grant limited to
  `blog/` still serves the cards a blog post links to, wherever they are
  stored. Paths say which targets a grant admits, not what a granted answer
  carries. Content some readers must never reach belongs in a separate realm
  (§3).
- **A card's raw `.json` is the whole card.** A `readSource` grant, or a
  card+json write grant, shows everything a narrower `read` leaves out (§3, §5).
- **Timing is not concealed.** A caller who can't read the realm gets the same
  bytes for a card a grant refused as for one that isn't there, but a refusal
  that evaluated a predicate takes measurably longer (§13).
- **A subtype that declares a compared field differently is left out of a
  `query` grant's search** (as a computed or query-backed field, another type, a
  list, or not at all), though a direct read may still admit its cards (§7).
- **A caller who can't read the realm doesn't name their cards.** The realm
  mints the id of every card they create (§4).
- **Opening a realm's history publishes its authors.** A grant on `RealmPath`
  (`@cardstack/base/realm-path`) that opens `readHistory` or
  `readAtRevision`, like a `'*'` or `users` permission that lets callers
  write, shows every caller it admits the Matrix id and display name of each
  revision's author and of each pending write's, including authors who no
  longer hold a grant on the realm. Open history only to callers who may know
  who wrote the realm.
- **An archived realm tells a caller only the policy admits that it is
  archived where a grant would admit them**, and tells every signed-in caller
  on the routes that serve stored bytes (§13).

## Sharing a workspace with someone

"Share my workspace with Alex", "give her read-only access", "only Sam can
approve". Tell the user two facts first: direct WRITE permission makes the
person a realm administrator, who can change everyone's permissions and the
policy (read permission does not). Only a realm administrator, meaning someone
with direct write permission, can change direct permissions (`_permissions`,
§3). A policy can be limited to particular
cards and operations, which direct permission cannot, so read-only sharing is a
policy granting `read` and `query` to someone with no realm permission. Do not
recommend direct read permission as the default answer.

When the user only asks how to share, answer and offer to set it up. Write
nothing until they say yes. Do not answer that permissions exist and stop, and
do not send them to a sharing panel.

- **Read-only:** a rule on `CardDef` with `read` and `query` grants, and a rule
  on `TsFileDef` (`@cardstack/base/ts-file-def`) with a `readSource` grant, so
  the workspace's own card types render for them (§5). All three use the `where`
  `realmConfig("collaborators") | any(. == actor())`, with
  `"config": { "collaborators": ["@alex:example.org"] }` in `realm.json`.
  Adding or removing a person later edits that list, not the policy. The code
  grant lets them read the workspace's module source, so tell the user. Grant
  `readSource` on `CardDef` only if they should see the raw `.json` (§5).
- **Only one person approves:** an `approve` grant whose `where` is
  `realmConfig("approver") == actor()` (§6), on the type that declares the
  operation. Anyone with direct write can still approve; a policy can't take
  that away.
- **Then link and check:** set `policy` on `realm.json` to the new card's
  absolute URL (§1). To set it in an existing `realm.json`, edit the file with
  `realm.fs.replace`, not `writeText`. Then you must run `explain` for the
  person's Matrix id, and `validate` as well (§9, §10), and tell the user the
  result: who can now do what. Anyone with write on the
  workspace can change or remove the policy (§1), so the share holds only as
  long as they leave it.

## Canonical syntax card

- **Link in `realm.json`:** `"policy": "https://<realm-url>/RealmPolicy/default"` (edit with `realm.fs.replace`, not `writeText`), plus optional `"config": { "collaborators": ["@user:example.org"] }` read via `realmConfig("collaborators")`.
- **Rule & grant fields:** `targetType: { module, name }`, optional `paths: ["blog/"]`, `grants: [{ operation, where?, paths?, snapshot? }]`.
- **Anonymous callers:** `where: "actor() == \"anonymous\""` (requires explicit `rateLimitRequests` and, for keyed `callApi`, keys that permit anonymous use).
- **Always verify after edit:** run `validate` on the policy card and `explain` for the target Matrix id before reporting done.

## References (load on demand)

Read only the sections your policy task needs:

- [`references/linking-and-card-shape.md`](references/linking-and-card-shape.md) — Linking a policy in `realm.json`, the `RealmPolicy` card shape, what a grant admits, and the `create` lane (§1–4).
- [`references/files-where-and-queries.md`](references/files-where-and-queries.md) — Files and source grants, writing `where` BXL predicates, `query` grants and search, and `snapshot: true` (§5–8).
- [`references/diagnostics-and-explain.md`](references/diagnostics-and-explain.md) — Debugging wrong policies, explaining access decisions, and authorization infrastructure (§9–11).
- [`references/anonymous-callers.md`](references/anonymous-callers.md) — Grants, limits, and safe defaults for callers who are not signed in (§12).
- [`references/refusals-and-grant-patterns.md`](references/refusals-and-grant-patterns.md) — Refusals callers see, choosing what to grant, and the pre-completion checklist (§13–15).
