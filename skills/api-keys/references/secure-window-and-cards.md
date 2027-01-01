# Opening the Secure Window (`open-secure-window`) from Cards

## The tool

`@cardstack/boxel-host/tools/open-secure-window` (default export,
`OpenSecureWindowTool`). Its input:

| Field                     | Holds                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `mode`                    | `enter-key` (add a key), `replace-key` (replace the key an operation sends), `share-key` (share one of the user's keys into a workspace), `swap-key` (put one of the user's keys into a workspace's suspended share), `connect` (sign in at a service through OAuth, see [below](#oauth-connections)), `approve` (approve the card's requests, see [Approving](#approving-a-cards-requests)) or `review-changes` (approve again what changed in them). Required |
| `cardId`                  | `enter-key`, `replace-key`, `connect`, `approve`, `review-changes`: the card instance whose operation needs the key, as a URL or prefix-form id                                                                                                                                                                                                                                     |
| `module`, `name`, `realm` | The same modes, for an operation on a card **type** instead of an instance: the type's module, its export name, and the workspace it is used in                                                                                                                                                                                                                                     |
| `operation`               | The same modes: the name of the operation that needs the key. Needs `cardId`, or `module` + `name` + `realm`. Required for `replace-key`, `approve` and `review-changes`                                                                                                                                                                                                            |
| `realm`, `share`          | `share-key`: the workspace the key is shared into (`realm`). Required. `swap-key`: the workspace and its suspended share (`share`, the share's id). `connect`, on its own: offers the clients shared into that workspace                                                                                                                                                                                                                                                   |
| `automations`             | `approve`, on its own: the ids of a workspace's automations that wait for the user's key approval, every one that [list-waiting-automation-approvals](#approving-a-workspaces-waiting-automations) listed. One confirmation approves them all |
| `automation`              | `approve`, on its own: the id of one automation to approve alone. List it with the same `automation` first, because its code differs from the whole workspace's while others also wait |
| `reason`                  | One short line the window shows, labelled as written by whoever opened it ("Weather Station needs your forecast service key")                                                                                                                                                                                                                                                       |

Every field **names** something; none carries a value. Never pass a key, a
token, a destination URL or anything secret. The window asks the realm server
what each name refers to and shows that, so a card can't make the window say
something the server doesn't.

It answers `status`:

- **`opened`** — the window is open.
- **`blocked`** — the browser's popup blocker stopped it. The app shows the
  user a small dialog with an **Open the secure window** button, which opens
  the same window on their click, and names the address to check. Nothing else
  for the caller to do.

It never says whether the user entered or shared a key, and nothing the app
can call does: the window has no handle back to the page, and a stored key
doesn't by itself change how the card's operation answers (see the last
section). Open the window once for what it is needed for; never reopen it in a
loop.

The tool refuses on a Boxel deployment that doesn't sign users in on the
secure origin, where the window would have no session. Say so to the user
rather than retrying.

## From a card

Give the user a button; on click, run the tool with the card's own
`toolContext`. A click is a user gesture, so the popup is usually let through.

```gts
import { on } from '@ember/modifier';
import { tracked } from '@glimmer/tracking';
import { CardDef, Component, contains, field } from '@cardstack/base/card-api';
import StringField from '@cardstack/base/string';
import OpenSecureWindowTool from '@cardstack/boxel-host/tools/open-secure-window';

class Isolated extends Component<typeof WeatherStation> {
  @tracked problem: string | undefined;

  addKey = async () => {
    let toolContext = this.args.context?.toolContext;
    if (!toolContext || !this.args.model.id) {
      return; // not in the app (prerender, a published page), or not saved
    }
    this.problem = undefined;
    try {
      await new OpenSecureWindowTool(toolContext).execute({
        mode: 'enter-key',
        cardId: this.args.model.id,
        operation: 'forecast',
        reason: 'Weather Station needs your forecast service key',
      });
    } catch (e) {
      // e.g. a Boxel deployment that offers no secure window
      this.problem = e instanceof Error ? e.message : String(e);
    }
  };

  <template>
    <button type='button' {{on 'click' this.addKey}}>
      Add your forecast service key
    </button>
    {{#if this.problem}}<p role='alert'>{{this.problem}}</p>{{/if}}
  </template>
}

export class WeatherStation extends CardDef {
  static displayName = 'Weather Station';
  @field city = contains(StringField);

  static isolated = Isolated;
}
```

- `execute` throws when the window can't be opened for what it was given (a
  deployment with no secure window, a card that isn't saved yet); show the
  message rather than leaving the click silent.
- Name the card and the operation, not the service's URL: the window shows the
  destination from the operation's declaration on the server.
- Don't render your own "blocked" message: the app already shows the fallback
  button.
- Don't read anything back from the window. There is no value to read, and the
  window has no handle back to the page.
- Whether people who aren't signed in may use a key is a setting on the key
  itself, its owner's to make: the **People who aren't signed in** checkbox
  when adding it (`enter-key`), or later from the key's page in the secure
  window, each with two optional anonymous caps, the calls a day and the calls
  a month all visitors together may make with the key across every workspace
  it is shared into. An empty cap field means no cap, and turning anonymous
  use off clears both. Visitors are always limited by their address, and
  together spend at most half of each share's daily budget and half of its
  monthly one, so signed-in readers keep the rest. Only a static
  key, a Google service account, or an OAuth client with grant type
  `client_credentials` takes the setting; a sign-in app and a connection are
  each person's own sign-in and never serve visitors. Where visitors can use
  it is the workspace policy's to say. A
  card for visitors is in [`api-integrations`](../../api-integrations/SKILL.md)
  §2: tell the key's owner to allow anonymous use on the key.
- To share a key into a workspace, pass `mode: 'share-key'` and `realm`. The
  window offers no choice about visitors; it reflects the workspace's policy.
  Where the policy opens nothing to people who aren't signed in, it is for
  signed-in people only. Where the policy opens a call that sends a shared key
  (`{{apiKey}}`) to them, sharing a key there means they **will** use it: the
  window says so in bold, and a key that doesn't allow anonymous use isn't
  shared there until its owner allows it on the key's page. `swap-key`
  follows the same rule: the window says visitors will use the key swapped
  in, and refuses a key that doesn't allow them. Before opening the
  window for such a workspace, warn the user in your reply that sharing means
  people who aren't signed in — anyone on the internet who opens its cards —
  will use the key, on the key owner's quota and bill, and that the key must
  allow it. Tell by the workspace's `realm.json` `policy` card: a grant whose
  `where` is `actor() == "anonymous"` on a `callApi` operation whose every
  credential slot is `{{apiKey}}` ([`api-integrations`](../../api-integrations/SKILL.md) §2).
- The other way round, a policy saved after keys were shared, asks first.
  Writing such a grant into a workspace's policy, where shared keys are
  approved for the operation it opens, makes Boxel show the person a list of
  the keys visitors will start using and the ones that will refuse them until
  their owners allow it. Only the person confirms it. Owners of keys that
  don't allow it yet are asked, on their keys page, to approve anonymous use
  or decline. Say so in your reply. If they choose
  **Don't save**, report that the policy wasn't saved; writing it again when
  they ask asks them again
  ([`realm-policy-authoring`](../../realm-policy-authoring/SKILL.md) §12).
- To replace the key an operation sends, pass `mode: 'replace-key'` with the
  same `cardId` and `operation` (see the last section).
- To have the user sign in at the service instead of pasting a key, pass
  `mode: 'connect'` with the same card and operation (see
  [OAuth connections](#oauth-connections)).
