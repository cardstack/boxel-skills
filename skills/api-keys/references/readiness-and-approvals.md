# Key Readiness (`@context.keyReadiness`), Card & Automation Approvals

## Asking first: `keyReadiness`

A card shouldn't render a control that is only going to be refused. Before
it calls an operation that carries a credential slot, it asks
**`@context.keyReadiness(operation, target)`** whether the call would have
its key, and shows what would fix it if not. `target` is the card (or its
URL), or a card class with `{ realm }` for an operation on a type, as for
`@context.canInvoke`. It is asked on the same request as `canInvoke` and
answers the same way: synchronously, from what the app already knows, and
re-rendering when the answer lands.

| Answer                | Means                                                                                                          | The card shows                                                                                                                                                              |
| --------------------- | -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ready`               | The call will have its key                                                                                     | The data; call the operation                                                                                                                                                |
| `needs-connect`       | None of the user's keys may be sent where the operation sends                                                  | A **Connect** button that opens the secure window in `approve` mode for this operation; its key choice adds a key, and `connect` mode is for a service the user signs in to |
| `needs-approval`      | The user has a key that could be sent there, but the operation isn't approved here, or not for use from a card | An **Allow** button that opens the secure window in `approve` mode for this operation                                                                                       |
| `needs-reapproval`    | What the operation sends changed since it was approved                                                         | A **Review changes** button that opens the secure window in `review-changes` mode for this operation                                                                        |
| `needs-admin`         | A key the workspace provides isn't set up for this, and the user can't set it up                               | "An administrator of this workspace needs to set this up", no button                                                                                                        |
| `needs-sign-in`       | Nobody is signed in, and the key the operation needs isn't available to signed-out visitors                    | Sign in. A card meant for visitors shows it when the share's key doesn't allow people who aren't signed in, or the slot takes the user's own key (`api-integrations` §2)                          |
| `credential-rejected` | The service rejected the key, and the realm server is holding it back until its next retry                     | That the service rejected the key, with Try again and Reconnect (`replace-key`)                                                                                             |
| `rate-limited`        | The user has made as many calls with this key as its owner's limit allows for now                              | The last data, and "Try again in a moment"; don't call until the limit refills                                                                                             |
| `over-budget`         | The key has served its owner's daily or monthly budget of calls                                                | The last data, and "This workspace's limit for this service is reached" ("your limit" for a `{{userKey}}` slot); no calls until the budget resets                          |
| `undefined`           | **Not known yet**                                                                                              | Nothing                                                                                                                                                                     |

**One button per answer the window fixes, for the one operation.** Pass the
operation the card is blocked on, never a list: the window gathers every
other operation on the card that needs the user's approval in this workspace
and approves them together ([Approving](#approving-a-cards-requests)). So a
card with six operations opens the window once, for whichever one it is
showing, and never loops over its operations. Open it once per click; the
answer the user comes back to is readiness asked again, not anything the
window says.

**Where the approval lets the key run.** The user approves an operation for
automations only (**On a schedule only**), or also for when a card is opened
(see [Approving](#approving-a-cards-requests)). Opened in the browser, the
window starts on **On a schedule and when the card is opened** unless the
operation was last approved for automations only; `boxel keys approve` starts
on automations only. For private data, tell the user to pick **On a schedule
only**. Approved for
automations only, a call the card itself makes is refused, so readiness asked
from the card keeps answering `needs-approval`, and **Allow** opens the page
where the user can allow it from the card too. Approved for both, readiness
answers `ready` and the card calls the operation. A card an automation fills
renders what the automation writes and offers setup as an action that is
always there rather than one gated on readiness; a live card calls the
operation on `ready`. Which to build, and why private data takes the
automation, is in [`api-integrations`](../../api-integrations/SKILL.md) §2 and
§4.

**`undefined` is never "not ready".** It is the answer while the realm is
being asked, where nothing can answer (a caller who may not invoke the
operation at all, a realm that sends no outside requests), and **always in
prerendered HTML**. Prerendered HTML is rendered once and served to every
viewer, so a Connect button in it would be shown to people who are already
connected. Branch on the named answers and render nothing for `undefined`.

An operation that carries no credential slot is `ready`. The answer names
what to show, never whose key fills a slot: a reader is never told who owns a
workspace's key, its name or its budget numbers: `over-budget` says only that
the limit is reached. See [When a call is over a limit](#when-a-call-is-over-a-limit).
A key the service rejected reads `credential-rejected` while
the realm server is holding it back; show what
[When the service rejects the key](#when-the-service-rejects-the-key) shows.

```gts
import { on } from '@ember/modifier';
import { tracked } from '@glimmer/tracking';
import { eq } from '@cardstack/boxel-ui/helpers';
import { CardDef, Component, contains, field } from '@cardstack/base/card-api';
import StringField from '@cardstack/base/string';
import OpenSecureWindowTool from '@cardstack/boxel-host/tools/open-secure-window';

class Isolated extends Component<typeof WeatherStation> {
  @tracked problem: string | undefined;

  get readiness() {
    return this.args.context?.keyReadiness?.('forecast', this.args.model);
  }

  // The one operation the card is blocked on; the window approves every
  // other operation on the card with it.
  openWindow = async (mode: 'approve' | 'review-changes') => {
    let toolContext = this.args.context?.toolContext;
    if (!toolContext || !this.args.model.id) {
      return;
    }
    this.problem = undefined;
    try {
      await new OpenSecureWindowTool(toolContext).execute({
        mode,
        cardId: this.args.model.id,
        operation: 'forecast',
        reason: 'Weather Station reads the forecast for your city',
      });
    } catch (e) {
      this.problem = e instanceof Error ? e.message : String(e);
    }
  };
  allow = () => this.openWindow('approve');
  review = () => this.openWindow('review-changes');

  <template>
    {{#if (eq this.readiness 'ready')}}
      {{! nothing in the way: call it from an action and render the answer }}
    {{else if (eq this.readiness 'needs-connect')}}
      <button type='button' {{on 'click' this.allow}}>
        Connect your forecast service
      </button>
    {{else if (eq this.readiness 'needs-approval')}}
      <button type='button' {{on 'click' this.allow}}>Allow</button>
    {{else if (eq this.readiness 'needs-reapproval')}}
      <p>The forecast changed what it sends.</p>
      <button type='button' {{on 'click' this.review}}>Review changes</button>
    {{else if (eq this.readiness 'needs-admin')}}
      <p>An administrator of this workspace needs to set this up.</p>
    {{/if}}
    {{#if this.problem}}<p role='alert'>{{this.problem}}</p>{{/if}}
  </template>
}

export class WeatherStation extends CardDef {
  static displayName = 'Weather Station';
  @field city = contains(StringField);

  static isolated = Isolated;
}
```

- **The card learns what changed only through readiness.** When the user
  comes back to the app from the secure window, every readiness answer on the
  page is asked again, and the template re-renders with the new one. Don't
  poll it, and don't read anything from the tool's result beyond `opened` /
  `blocked`.
- **Advisory, like `canInvoke`.** The call checks its approval again, so a
  `ready` card still handles a refusal from the call itself.
- Guard on `keyReadiness` being there (`?.`): it is absent where nothing can
  answer.

## Approving a card's requests

`approve` opens the window for one operation; the window shows **every
`callApi` operation on that card definition, in that workspace, that needs the
user's approval**, one confirmation for all of them. It leaves out what is
already approved and unchanged, and never mixes in another card's operations
or another workspace's, even another card calling the same service.

- **Grouped by where they send**: the service's domain in large type once per
  group, its full host and path beneath, then one line per operation, led by
  its `label` (or its name split into words), with its method, path and where
  the key goes, expanding to the full request. Write each `label` as what the
  user is agreeing to ("List your open pull requests"); it is shown beside the
  request, never instead of it.
- **One key choice per slot** covers the whole batch. Keys already allowed to
  go where the batch sends come first, and one that fits is chosen already;
  "Add a new key" is beside them, so `needs-connect` needs no separate
  `enter-key` first.
- **A key's first send to a host** — a key with no grant where a group sends —
  is said in that group, by the full host: "Work GitHub token hasn't been sent
  to uploads.github.com before." The Approve button is the one confirmation,
  and beside it a line sums up each host a key goes to for the first time.
- The user can untick an operation to leave it unapproved.
- **Approval is once, not per call.** The window calls the card's requests
  "calls". An approval covers every card of that type in the workspace (one
  card, for an operation approved `perInstance`), and from then on the
  platform makes those calls without asking, until the card changes a call,
  which brings `needs-reapproval`. The key's limits bound the calls day to
  day.
- **When calls run**: **On a schedule only**, or **On a schedule and when
  the card is opened**, which lets a card, the AI assistant or the CLI invoke
  the operations too. The window starts on the second unless the operation
  was last approved for automations only. Choosing the second shows
  one warning for the whole batch. For the user's own key (`{{userKey}}`):
  "Any card you open can make these calls as you and read what comes back."
  For a workspace's share (`{{apiKey}}`): "Any card a reader of this realm
  opens, from any realm, can make these calls with this key and read the
  responses. Allow this only for a key whose responses aren't private, and
  that the service limits to reading." A share's first approval for
  interactive use also asks for the share's daily budget. There is no choice
  here for people who aren't signed in: the workspace's policy and the key's
  own setting decide (above). Where the policy opens a ticked operation to
  visitors and the chosen share's key allows them, its group says "Anyone can
  use it for requests to <domain> (<host and path>), including people who
  aren't signed in.", and the confirmation says anyone on the internet who
  opens the card can make these calls; where the key doesn't allow them, it
  notes that people who aren't signed in are asked to sign in. Card
  code is not sandboxed per realm origin, which is why the window warns:
  [`api-integrations`](../../api-integrations/SKILL.md) §2 has the whole of it.
- **`review-changes`** is the same flow with only the operations whose request
  changed since they were approved, each showing what changed, field by field.
  Changing an operation's `label` or `output` changes nothing that needs
  approving again; changing its URL, headers, body, or where the key goes does.
- The user can also approve a key for a card ahead of time, from the key's
  page in the window (**Use with a card…**), or from a terminal with
  `boxel keys approve` (see
  [`api-integrations`](../../api-integrations/SKILL.md) §8), which confirms a
  key's first send to a host in this window too.
- **From a terminal, `boxel keys approve <name>` names what fills the slot:**
  one of the user's keys by its name for a `{{userKey}}` slot, and their
  share in the workspace by the share's **label** for an `{{apiKey}}` or
  `{{apiKey:name}}` slot. [`api-integrations`](../../api-integrations/SKILL.md)
  §8 has the whole of it.

## Approving a workspace's waiting automations

An automation whose calls send a key waits for the key's owner to approve it
(_waiting for key approval_) when it is switched on, and again when someone
adds or changes a call or a webhook trigger, changes who pays, or raises a
limit. A workspace can have many such automations at once, each with several
calls. Showing every call of every automation in the popup would make it a
page nobody reads, so the popup stays short and the assistant explains the
change in the chat first:

1. **List** with the `list-waiting-automation-approvals` tool and the
   workspace (`realm`). It answers `automations` (each with `id` and
   `title`), `changes` (a few short lines, such as "First approval (all 5)",
   "New call: Digest postToSlack", "The script changed (2 of 5)"), `calls` (how many calls the approval covers), `code` (such as
   `K7-4QF`) and `remaining` (calls past what one confirmation takes, asked
   for once these are approved). `visible` false means the user
   isn't a direct writer of the workspace and sees nothing to approve.
   To approve one automation alone, pass its id as `automation` here, and as
   `automation` instead of `automations` to `open-secure-window`: a code covers
   exactly the automations listed.
2. **Explain** in a few plain lines what changed and what the automations
   do with the keys, from `changes`. Don't paste every call; the popup shows
   them on request.
3. **Quote the code, and say why.** The popup shows the same changes and
   the same code beside its Approve button. Tell the user to approve only
   when both match what you explained, and otherwise to close the popup
   without approving: it then asks about something other than what you
   explained. A bare code with no reason looks like noise and
   gets ignored.
4. **Open the popup once** with `open-secure-window`, mode `approve` and
   `automations` set to every listed id. The user's click there is the
   approval. A "yes" in the chat never approves anything, and never say an
   automation is approved because the user agreed in the chat.

The popup shows what changed in a few lines followed by the code, starts on
**On a schedule only**, and hides the automations, the calls and the keys
behind a **Show the 5 automations and 35 calls** toggle. The details open on their
own when the user has a key to choose, when a call's request changed, when a
key goes to a host for the first time, or when approving lets people who aren't
signed in use a key. The realm server checks that the
summary the popup showed still holds when the click lands, and refuses the
approval if it changed in between (a new call, a raised limit, a script or
params edit; a schedule change doesn't count); list again and repeat.

**An edit to an automation's script or params doesn't ask again.** The
automation keeps running with the calls, keys and limits already approved,
and no key owner is asked or told.

The Automations section of the workspace's config shows the same summary
and code, with one **Review and approve** button, and the key's page in the
secure window groups requests from automations that make the same calls, so
one approval covers all of them. From a terminal, `boxel automations changes
--realm <url>` prints the lines and the code, and `boxel automations approve
--realm <url>` opens the page once for all of them
([`api-integrations`](../../api-integrations/SKILL.md) §8).
