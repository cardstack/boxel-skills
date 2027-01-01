---
name: card-definition-syntax
description: 'Use when writing, editing or reviewing a CardDef or FieldDef in a .gts module: its extends, @field declarations and their options, computeVia formulas, enumField, static displayName and icon, primitive fields and @operation declarations. Says which forms the platform can read without running the module, which it rejects, and the fix for each. Activates on a reason code such as js-compute, bxl-string-form, class-factory, non-literal-extends, non-reference-type, unknown-option or derive-call-banned, on a `@cardstack/boxel/definition-syntax` lint message, on a `@boxel-codemod` comment or the "Computed fields" report in workspace settings, on "computed field", "computeVia function", "mixin", "field factory", and on "why is this definition rejected".'
boxel:
  kind: skill
---

# Card definition syntax

A card or field definition is TypeScript that uses the card API's decorators, but only part of TypeScript is allowed in the places that decide what a card stores and how it is searched. The realm server reads those places with a parser and never runs them, so each has to be written in a form the parser can read. Everywhere else, such as in templates and methods, any JavaScript is fine.

**Write every new definition in the allowed forms**, even where a rejected form works.

## What a rejected form does

An environment's `INDEXING_STAGE` decides what happens to a definition that uses a rejected form, and what lint says about it:

| `INDEXING_STAGE`                               | A definition that uses a rejected form                                     | Lint             |
| ---------------------------------------------- | -------------------------------------------------------------------------- | ---------------- |
| `shadow` (stage 1, and the default when unset) | Works. The browser indexes every card.                                     | Silent           |
| `browser-fallback` (stage 2)                   | Works. The browser indexes its cards, and Node indexes the others.         | Warns            |
| `node-only` (stage 3)                          | Its cards become error rows, which keep showing their last indexed values. | Reports an error |

A form whose entry says it fails in the browser too fails in every stage.

The realm server never refuses to save a module because of its syntax, in any stage. When you edit a module that already uses a rejected form, change the definitions the request touches and mention the rest.

Whoever runs the environment sets its stage, so don't change it to silence a message.

## When Boxel rewrites a workspace's computed fields

Boxel is rewriting JavaScript `computeVia` functions as formulas, one workspace at a time, in one commit for each. Fields it can't rewrite keep their JavaScript, with a comment that starts with `@boxel-codemod` and says what to write instead.

**Where the report is.** A realm administrator (anyone with write access) finds it under **Computed fields** in the workspace's settings: open the workspace's menu and choose **Realm Settings**. No one else sees the section, and it isn't there until Boxel has a report to show. When a user asks what is happening to their computed fields, or whether they have to do anything, send them there: only a signed-in administrator can read it.

**Before the workspace's turn,** it gives the earliest date while that date is still ahead, says so when Boxel hasn't set one, and lists:

- **What you need to change.** Each note says what to write instead, and most link to their entry as "Read about" and the reason code. Fix these as you would a lint message: find the code under [Reason codes](#reason-codes) and follow the entry's **Fix**. A code with no entry of its own, such as `reads-clock`, is about the body of a JavaScript function: it falls under `js-compute`, and the note's message says what to write. A file Boxel can't read is listed here too, with no code: correct the file, for example its syntax error.
- **Cards Boxel will stop indexing.** Once every workspace is rewritten, search shows no new changes to cards of these types until the files named beside each are changed. Fix these files first.
- **Fields that change for empty values.** Boxel rewrites these as they are written now. For a card that leaves a value empty, the formula gives a different value than the JavaScript, and a template, a search or another field that uses the value can stop working. To keep today's value, change the JavaScript as the note says before the rewrite, and Boxel's formula will give that value too.
- **Fields Boxel will rewrite.** These need nothing from you, apart from a fallback for any that is also in the list above.
- **Places waiting on code elsewhere.** The cause is in another workspace or in Boxel itself. Leave these, or write each field as a formula yourself.

**After it,** the section lists what Boxel rewrote and what is still left. To find the comments, search the workspace's `.gts`, `.ts`, `.gjs` and `.js` files for `@boxel-codemod`: a comment about a shared helper is in the helper's own file. Write the formula, then delete the comment.

**Formulas that differ from the JavaScript** when a card leaves a value empty have a list of their own. Check what uses each value: a template, a search or another field can have stopped working. If the difference matters, guard the formula, not the JavaScript it replaced: give the value a fallback, as in `(.note // "")`, or test for it first, as in `if .due == null then null else … end`. The list is from the day of the rewrite, so a formula stays in it after you guard it.

**To undo the rewrite,** use the command the section shows, `boxel realm revert <revision> --realm <workspace URL>`. It puts the whole workspace back to the revision before Boxel's first rewrite, so it also undoes every later edit. Preview it with `--dry-run`, and ask the user before you run it. To put back one file, add its path after the revision. Boxel leaves a file alone once someone has put it back, and the section lists it under **Files Boxel leaves alone**. Once every file is back, the section says the rewrite was undone and shows no command.

The report is as of its last check, which it gives at the end. A field you fix stays listed until the next one.

## Reading a lint message

In the `browser-fallback` and `node-only` stages, lint reports these codes through the realm server's `_lint` endpoint, which the Boxel CLI and code mode call, and in an editor whose own environment sets `INDEXING_STAGE` to one of them. In `shadow`, or in an editor where it isn't set, lint reports none, so a clean lint says nothing about whether a definition uses the allowed forms. A save that succeeds doesn't either: the realm server never checks, and not every tool that saves a module shows these messages.

A message comes from the ESLint rule `@cardstack/boxel/definition-syntax`. It says what to change, then gives the reason code and a link to the code's entry:

> `computeVia` must be a BXL formula written here with `bxl`, not a function, a constant or a bare `fx` or `jq` literal. (js-compute: https://github.com/cardstack/boxel/blob/main/docs/card-definition-syntax.md#js-compute)

- **To fix one,** find its code under [Reason codes](#reason-codes) and follow the entry's **Fix**. The link goes to the same entry in Boxel's own reference. Don't disable the rule: that hides the message, and the form is still rejected.
- **Only the `_lint` endpoint looks at what a module imports.** It reads the modules a definition's imports lead to and judges the parents, field types, `as` classes and helpers they declare. It reads them as they are saved in their realms, not as your local copies are, so push or save a module before you lint one that imports it: in one `run-realm-code` script, write it first. An editor looks none of them up: of an import, it reports only a class or helper from a package or a module the app provides. An import from a URL, such as a CDN's, needs `_lint`.
- **Lint says nothing of an import it can't follow,** and no message says so. That is a module that isn't saved yet, that you may not read, or that doesn't parse or export the name. Nor does it look up a class of the base realm, so `contains(Component)` gets no message, or anything an automation run's lint imports. When the lookup takes longer than five seconds, or a realm answers one of its reads with an error, lint says nothing of any import from a realm. The result's `importsNotChecked` then gives the reason: the Boxel CLI prints it as a note, and the MCP tools list the file under that name. Lint again in a moment. When lint couldn't follow an import, check yourself that a parent or field type is a realm's card or field class (`non-realm-definition`, `class-factory`), that an `as` names one the formula can use (`bxl-options`), that each `bxl.with` key is the helper's `def` name, and that the helper has no fault inside it, is called with the right number of arguments and has every helper it needs passed too.
- **A fault inside an imported helper is reported where it is passed,** at its key in `bxl.with`. Most of those messages start with `In the helper`. Fix it in the helper's module. That module's own lint reports it only when a computed field there uses the helper.
- **Some faults are reported only in the imported module,** so lint that one too: a class whose `extends` or `displayName` can't be read, a helper with a `${…}` in it, and a helper exported under another name than its `def`. A class that builds on something other than a card or field is the other way round: it is reported where it is used as a parent or a field type.
- **Lint fixes most `bxl-string-form` messages** in the source it returns, and doesn't report the ones it fixed. `run-realm-code` saves that source, and code mode puts it in the editor when you run **Format with Boxel**. The CLI saves it only with `boxel file lint --fix`, without `--json`. Without a fix it reports the problem and marks it `[fixable]`. A message that stays after a fix needs the formula rewritten by hand, for example because the string holds a backtick or is kept in a constant.
- **A lint's line numbers are those of the source it returns,** after fixing and formatting. `run-realm-code` saves that source, so its lines match the saved file: read the file again before you fix one. The endpoint can also check a source without changing it (`_lint?check=definitions`), reporting problems at the lines it was sent. The Boxel CLI asks for that. Code mode and `run-realm-code` don't.
- **The Boxel CLI gives these messages at your file's own lines,** formatted or not, from both `boxel lint` (a realm, or one file in it) and `boxel file lint` (one file, or a local one with `--file`). Messages from every other rule keep the lines after fixing and formatting. `[fixable]` marks a problem that `boxel file lint --fix` repairs, and the output ends with the command. For a local file, keep `--file <local file>` in it, or the fix goes to the copy in the realm. `--fix` also formats the file and applies every other autofix, then lists what is left at the lines it saved. Read that list: a repaired formula can show a further problem that its string form hid, such as a call to `NOW()`. `--json` never writes, and gives each problem's `code`, `url` and `fixable`, and the `stage`. At `shadow` the rule is off, so a clean result says nothing. With neither `stage` nor `definitionsNotChecked`, either the CLI or the realm server doesn't have this check: the lines are those after fixing, and what a fix would repair isn't listed. When the output says a file's definitions "couldn't be checked as written", any definition problem listed for the file is at its line after fixing. Fix the reason it gives and lint again: usually a platform import the file lacks, such as `field`, or a name it imports twice. `--fix` repairs both. Until then the file isn't clean, even when the output also says `No lint issues found`.
- **`boxel realm push` warns before it uploads.** It checks only the `.gts` and `.ts` files it is about to send, prints up to 20 problems on stderr at the local files' own lines, and gives the total, then uploads them as usual. A problem never stops the push or changes its exit code, so don't push again because of one: fix the local file, then push that change. `--dry-run` prints them too. To repair one marked `[fixable]`, use the command it prints. When several files have problems, the command has `<path>` in place of the file: run it once for each file with a `[fixable]` problem. Files that "couldn't be checked before the upload" were uploaded unchecked. The note names only the first and counts the rest, so lint every module you pushed. Imports are judged by the modules the realm had before the push, so lint a module again after pushing it together with one it imports. No warning isn't a clean result: the push says nothing when the rule is off, or when the CLI or the realm server doesn't have this check. `boxel realm sync` and `boxel file write` don't check.
- **Boxel's MCP tools return these messages with the save.** `boxel_edit_file` and `boxel_create_files` save the source the lint returns, whatever this rule says about it, and list its messages in the answer's `definitionSyntax`. Each has the file's `path`, the `line` in the saved file and that line's text as `source`. When the list is cut, `definitionSyntaxCount` is how many there were, and `definitionSyntaxUnlisted` names any file left with none listed: the next edit of it lists them. Fix the ones in what you wrote, for at most three rounds, and tell the user about the rest. A module lint skipped, as too large or for want of memory, is named in `notLinted` instead: it wasn't checked, so tell the user the reason its `message` gives. `boxel_create_files` lints every file before it saves any, so it doesn't check what one file imports from another created in the same call: create the imported module in an earlier call, or check those imports yourself.
- **"Card definition syntax wasn't checked"** means the Node running ESLint couldn't load the rule's parser. It says nothing about the card.

## At a glance

```gts
import type { TemplateOnlyComponent } from '@ember/component/template-only';
import {
  CardDef,
  Component,
  contains,
  field,
  linksTo,
} from '@cardstack/base/card-api';
import enumField from '@cardstack/base/enum';
import NumberField from '@cardstack/base/number';
import StringField from '@cardstack/base/string';
import { bxl } from '@cardstack/bxl';
import { Customer } from './customer';

const InvoiceIcon = <template>
  <svg viewBox='0 0 24 24' ...attributes><path d='M4 4h16v16H4z' /></svg>
</template> satisfies TemplateOnlyComponent<{ Element: SVGSVGElement }>;

const InvoiceStatus = enumField(StringField, {
  options: ['draft', 'sent', 'paid'],
});

export class Invoice extends CardDef {
  static displayName = 'Invoice';
  static icon = InvoiceIcon;

  @field customer = linksTo(() => Customer, { searchable: true });
  @field status = contains(InvoiceStatus);
  @field subtotal = contains(NumberField);
  @field taxRate = contains(NumberField, {
    description: 'A percentage, such as 8.25',
  });
  @field total = contains(NumberField, {
    computeVia: bxl`ROUND(Subtotal * (1 + TaxRate / 100), 2)`,
  });

  // Nothing below decides what is stored or searched, so any JavaScript works.
  get isLarge() {
    return this.total > 1000;
  }

  static embedded = class Embedded extends Component<typeof Invoice> {
    <template><@fields.customer /> owes <@fields.total /></template>
  };
}
```

### Exact Platform Import Paths (Prevent Compile 404s & Blank Renders)

- **Base field modules (default exports, exact slugs):** `@cardstack/base/string`, `@cardstack/base/number`, `@cardstack/base/boolean`, `@cardstack/base/date`, `@cardstack/base/datetime` (**no hyphen** — never `date-time`), `@cardstack/base/markdown`, `@cardstack/base/url`, `@cardstack/base/email`, `@cardstack/base/phone-number`, `@cardstack/base/currency`, `@cardstack/base/percentage` — never append `-field` (not `string-field` or `number-field`).
- **`enumField`:** default export — `import enumField from '@cardstack/base/enum'`, called as `enumField(StringField, { options: ['a', 'b'] })`.
- **Icons (`@cardstack/boxel-icons`):** per-icon subpath default import (`import TrophyIcon from '@cardstack/boxel-icons/trophy'`) — **never** barrel-import `from '@cardstack/boxel-icons'`.
- **Pret UI (`@cardstack/pretui/components/*`):** **named** import (`import { Chip } from '@cardstack/pretui/components/chip'`) — never default-import (compiles 200 OK but renders blank).

**Always use thunk form `linksTo(() => Target)` / `linksToMany(() => Target)` on mutually linked or self-referencing cards.** Static TypeScript does not catch eager ESM cycles (`linksTo(Target)`), but live `boxel_index` fails at runtime with an undefined class error when modules evaluate in a cycle.

## Computed value: formula, getter or template?

- If it is searched, sorted, filtered, or read by another field or card, write a `computeVia` formula in BXL. [`bxl-authoring`](../bxl-authoring/SKILL.md) covers writing one.
- If it is only displayed, use a getter or the template. JavaScript is fine there.
- If it depends on the current time or on who is looking, such as an age, "3 days ago" or "overdue", it can't be a field. Store the date, and work the rest out in the template or a getter.

## What may stay ordinary JavaScript

The parser skips these, so they can hold any JavaScript. A formula can't reach them.

- Templates: `static isolated`, `embedded`, `fitted`, `atom`, `edit`, `head`, `markdown` and any others.
- Methods, getters, properties without a decorator, and other statics.
- The `configuration` field option and the `options` of an `enumField`, which shape editing and display.
- Functions, constants and components at module level, unless a definition depends on one.

## Reason codes

Each rejected form has one code. Its entry has the rule, an allowed example, a rejected example and the fix. Codes never change meaning.

### Names, classes and fields: [`references/definitions.md`](references/definitions.md)

| Code                                                                             | What is rejected                                                                                       |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| [`platform-name-not-static`](references/definitions.md#platform-name-not-static) | `field`, `contains`, `bxl` and the like stored, passed around or wrapped                               |
| [`non-literal-extends`](references/definitions.md#non-literal-extends)           | `extends` with a mixin call or other expression                                                        |
| [`class-factory`](references/definitions.md#class-factory)                       | A definition from a function call, or a parent or type that is a function, a constant or a plain class |
| [`non-realm-definition`](references/definitions.md#non-realm-definition)         | A parent or field type from npm, a CDN or an app module                                                |
| [`non-literal-display-name`](references/definitions.md#non-literal-display-name) | A `displayName` that isn't a string literal, on the class or one it extends                            |
| [`non-literal-icon`](references/definitions.md#non-literal-icon)                 | An `icon` that isn't the name of a component                                                           |
| [`non-literal-captures`](references/definitions.md#non-literal-captures)         | A `static captures` that isn't written out as object literals, or a computed `useAsThumbnail`          |
| [`field-initializer`](references/definitions.md#field-initializer)               | A `@field` whose value isn't a direct `contains` or `linksTo` style call                               |
| [`non-reference-type`](references/definitions.md#non-reference-type)             | A field type that isn't a class's name, such as `contains(() => Name)`                                 |
| [`options-not-literal`](references/definitions.md#options-not-literal)           | Field options in a variable or with a spread                                                           |
| [`unknown-option`](references/definitions.md#unknown-option)                     | A field option the platform doesn't have, such as `required`                                           |
| [`non-literal-option`](references/definitions.md#non-literal-option)             | A constant, call or `${…}` in `searchable`, `query`, `description`, `eager`                            |
| [`non-literal-serializer`](references/definitions.md#non-literal-serializer)     | A `[fieldSerializer]` that isn't a string literal                                                      |
| [`unknown-serializer`](references/definitions.md#unknown-serializer)             | A `[fieldSerializer]` the platform doesn't have                                                        |
| [`serializer-override`](references/definitions.md#serializer-override)           | `[serialize]`, `[deserialize]`, `[queryableValue]` or `[formatQuery]`                                  |
| [`operation-form`](references/definitions.md#operation-form)                     | An `@operation` that isn't plain data                                                                  |

### Formulas and helpers: [`references/formulas.md`](references/formulas.md)

| Code                                                                                        | What is rejected                                                                          |
| ------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| [`js-compute`](references/formulas.md#js-compute)                                           | A JavaScript function as `computeVia`                                                     |
| [`bxl-string-form`](references/formulas.md#bxl-string-form)                                 | `bxl('…')`, `expression(…)`, `expr(…)`                                                    |
| [`bxl-interpolation`](references/formulas.md#bxl-interpolation)                             | `${…}` or `+` building a formula                                                          |
| [`bxl-options`](references/formulas.md#bxl-options)                                         | Any formula option but `as`, or an `as` class that is neither exported nor a field's type |
| [`bxl-syntax`](references/formulas.md#bxl-syntax)                                           | A formula that doesn't parse                                                              |
| [`with-not-literal`](references/formulas.md#with-not-literal)                               | `bxl.with` given a spread, a variable or a later helper                                   |
| [`unknown-helper`](references/formulas.md#unknown-helper)                                   | A call to a function that is neither built in nor passed                                  |
| [`with-key-mismatch`](references/formulas.md#with-key-mismatch)                             | A `bxl.with` key that isn't the helper's `def` name                                       |
| [`helper-name-mismatch`](references/formulas.md#helper-name-mismatch)                       | A helper exported under another name than its `def`                                       |
| [`helper-not-one-def`](references/formulas.md#helper-not-one-def)                           | A helper literal with more than one `def`, or any other imported value passed as a helper |
| [`helper-shadows-builtin`](references/formulas.md#helper-shadows-builtin)                   | A helper with a built-in function's name                                                  |
| [`recursive-helper`](references/formulas.md#recursive-helper)                               | A helper that calls itself                                                                |
| [`derive-call-banned`](references/formulas.md#derive-call-banned)                           | `NOW()`, `TODAY()`, `RAND()`, `env`, `error` and the like                                 |
| [`derive-context-banned`](references/formulas.md#derive-context-banned)                     | `@User`, `$new`, `$old`                                                                   |
| [`derive-try-banned`](references/formulas.md#derive-try-banned)                             | `try` and `try … catch`                                                                   |
| [`derive-assignment-banned`](references/formulas.md#derive-assignment-banned)               | jq's `=`, `\|=`, `+=`                                                                     |
| [`derive-recursive-descent-banned`](references/formulas.md#derive-recursive-descent-banned) | jq's `..`                                                                                 |
| [`derive-control-flow-banned`](references/formulas.md#derive-control-flow-banned)           | `label` and `break`                                                                       |
| [`derive-format-banned`](references/formulas.md#derive-format-banned)                       | `@json`, `@csv`, `@uri` and other format filters                                          |
| [`derive-def-recursive`](references/formulas.md#derive-def-recursive)                       | A `def` inside a formula that calls itself                                                |
