# Removal check — what depends on this

Part of [`review-listing`](../SKILL.md). Links are relative to this file.

_Find everything that points at a card, command, skill or file before it is removed, moved or renamed._

A file's path is its address, so a move or a rename is a removal plus an addition. Little warns you afterwards. A skill whose command is gone still loads and still tells the assistant to use it; only the tool is missing.

You report. You remove nothing unless asked. Every check ends **pass**, **fail** or **not run**, with evidence.

## 1. List what is going away

Name every file, and take a command, card or field together with its Spec: a listing links the Spec, not the module. On a pull request, the deleted and renamed files are the list. A file that stays but loses an export, or a command that loses or renames an input, counts too: list the export or the input.

## 2. Find what points at it

Search the text of every `.json`, `.gts`, `.ts` and `.md` file for the **file's name without its extension**, not for its full path: most references are relative (`../commands/apply-plan`), so a search for the full path misses them. For a whole folder, search for the folder's name. Then:

1. Read each hit and work out the path it points at. Drop the ones that land on another file with the same name. Do not drop a hit because of its own file name: a Spec or a listing is often named after the thing it describes (`Spec/image-utils.json` for `commands/image-utils.ts`).
2. Search again for the class or export name, and for the name a person would use ("the seating command"). Instructions and readmes name things in plain words.
3. When a hit is itself going away, such as the command's Spec, search for that file too. Stop when nothing new turns up.

If the file is already deleted on the branch, the search is the same, and each hit is a reference that is broken now. A search that finds nothing at all, not even the file's own Spec, is more likely a mistyped name than a clean result: search for something you know is linked first.

## 3. Decide each one

Each dependent is handled in the same change, or the check fails.

| What depends on it | What breaks | What to do |
|---|---|---|
| **Skill**: a tool in `commands` or `boxel.tools`, or a step in its instructions | It loads without the tool and still tells the assistant to use it | Point it at the replacement, or remove the tool **and** the steps that mention it |
| **Card made from it**: `adoptsFrom` | The card cannot render | Move the cards to another type first, or keep the module |
| **Card that links to it**: `relationships` | A broken link, in every listing whose examples reach that card | Relink it, or remove the link |
| **Listing**: specs, examples, supporting cards, skills, images, license, tags | That part is missing from the page or from what installs | Relink it, then run step 2 of [`review-listing`](../SKILL.md) on that listing |
| **Spec**: `ref.module` | Install cannot copy the module | Repoint or remove it, then check the listings that link that Spec |
| **Import** in another module | That module, and everything that imports it, fails to load | Repoint it |
| **Readme or other text** | Wrong instructions | Edit it |

## 4. What a search of one repository cannot show

- **Other repositories.** Search the `cardstack` organisation for the path. Boxel's tests load some catalog files, listed in `packages/catalog/test-subset.json` in the boxel monorepo; removing one needs a paired boxel pull request.
- **People's workspaces.** Their cards, skills and modules can point at `@cardstack/catalog/<path>`, and nobody can list them all. So a module that has shipped is not simply deleted. Leave a file at the old path that re-exports the new one:

  ```ts
  export * from '../new/path';
  export { default } from '../new/path'; // only when it has a default export
  ```

  Imports and `adoptsFrom` keep working. A search that filters by the old type does not: cards are indexed under the new module. If there is no replacement, say plainly in the report that existing users lose it.
- **Host tools** (`@cardstack/boxel-host/tools/…`). Skills and cards use them by name, so removing or renaming one needs the same search over the catalog and the skills.

## 5. Report

Lead with the answer: safe to remove, safe once these are handled, or not safe. Then one row for each dependent.

| Dependent | Kind | What breaks | Handled in this change |
|---|---|---|---|

- **Safe:** nothing points at it, and every check in step 4 was run.
- **Not safe:** a dependent is not handled. List the worst first: what a person would hit before what only an author would.
- **Not proven:** nothing found, but a check in step 4 not run. Name it.
