# Assistant Key Flows, Stored Keys, Rate/Budget Limits & Rejections

## In the AI assistant

The tool is declared in this skill and in the index, so it is callable from
the first step.

- **When you learn the user's key is needed, call it once.** The signal is an
  operation refused "Binding not approved" whose message names a credential
  slot "for the invoking user's own key", or a card that says it needs the
  user's key. A slot "for the realm's key" is filled by a key the workspace
  holds, so it is never a reason to open the window. Use
  `approve` with the card and the one operation (the window gathers the rest),
  `review-changes` for an operation refused "Binding needs re-approval",
  `connect` when the card says the user signs in at the service, or
  `share-key` with the workspace.
  Call it once per card in a conversation: the window gathers the card's other
  operations, so a refusal of another of them, or the same refusal coming back
  after the user approved, is not a reason to open it again.
- **"Interactive use not approved"** means the operation is approved for
  automations only, so a call from the assistant is refused and
  nothing is sent. If the window hasn't been opened for this card in the
  conversation, call the tool once with `approve` and the card and that
  operation, and say in the same reply what you opened and why. If it's the
  user's own key, they can allow it there under **On a schedule and when the card is opened**, after which the assistant can run it. For a key shared into the
  workspace, whoever shared it allows it, and the window tells the user
  there's nothing for them to approve. If the window was already opened for
  the card, don't open it again: say the operation stays refused from the
  chat unless it is allowed under **On a schedule and when the card is opened**.
- **In the same reply, say what you opened and why**: which card needs which
  key, that the user enters it in Boxel's secure window, and that the window's
  address bar should show Boxel's secure address. If the tool answered
  `blocked`, tell them to use the **Open the secure window** button.
- **Never ask for a credential in the chat.** No "paste your API key here", no
  "send me your token". If the user pastes one anyway, don't use or repeat it;
  tell them to enter it in the secure window instead, and to replace the key
  with the service, since it has been exposed.
- **Never build something that collects a key**: no field, form, card or file
  for one, and no suggestion to make one.

## What a stored key does

Entering a key stores it for the user; sharing one puts a reference to it into
a workspace. Neither fills an operation's credential slot (`{{userKey}}`,
`{{apiKey}}`): an approval of the operation in that workspace does, given in
the window's `approve` mode. So:

- An automation's run sends the key once the key's owner has approved the
  operation there.
- A card, the assistant or the CLI invoking the same operation sends it only
  when the approval allows interactive use (**On a schedule and when the card is opened**).
  Approved for automations only, the call is refused
  `interactive-use-not-approved`; before any approval, `binding-not-approved`.
  Either way nothing is sent, and `@context.keyReadiness` reads
  `needs-approval` for it.

Once the user has approved for automations only, tell them an automation's
runs can now send the key, and that nothing runs until a direct writer of the
workspace switches the automation on, rather than retrying from the card. See
[`card-operations-authoring`](../../card-operations-authoring/SKILL.md) §2 for
slotted operations, [`api-integrations`](../../api-integrations/SKILL.md) for a
card an automation fills, and
[`automation-authoring`](../../automation-authoring/SKILL.md) for writing the
automation that schedules the calls.

An automation that someone else switched on can wait on the user. When the
automation sends a key the user owns, the automation waits for the user's
approval, and the notice offers **Review and approve…**, which opens the
`approve` page for the automation and covers every operation the user's
approval is missing for in one confirmation. When no share in the workspace
holds a key for an `{{apiKey}}` slot, the automation waits for a realm
administrator to share one, and the notice offers **Share a key…**. Sharing a
key is half of it: the user then approves the automation's use of the shared
key, which the same notice asks for once the key is shared, and the
automation waits for that approval. Boxel tells the user through API Keys in the profile menu
and the dot on the avatar, which count the user's unread notices, and the key
page that API Keys opens lists each automation, the workspace, each operation
and where the operation sends. Opening the key page takes the notices out of
the count; the page keeps listing a notice until the approval lands, a key is
shared, the operation leaves the automation's card, or the automation stops
waiting. So when the user asks what the count on API Keys means, or why an
automation in a workspace isn't running, send them to API Keys in the profile
menu.

From a terminal, `boxel keys` adds and shares keys, and connects accounts
through OAuth, too (same section, and [OAuth connections](#oauth-connections)).

## When a call is over a limit

A key's owner sets how much of it anyone may spend: a number of calls each
person may make at once, refilled over time, and a daily and a monthly budget
of calls for the key across everyone. A key nobody set limits on gets
Boxel's defaults (25 calls at once, then 15 a minute; 2,400 calls a day). Only
calls from a card, the AI assistant or the CLI count; an automation's don't. A share's first approval for interactive use asks its owner for the
share's daily budget, since every reader of the workspace can then spend it. A share whose key allows people who aren't signed in limits each visitor by their address, keeps visitors together to at most half of its daily budget and half of its monthly one so signed-in readers keep the rest, and the key's daily and monthly anonymous caps, when set, bound what visitors together spend a day and a month across every workspace the key is shared into. A call over a limit is refused before anything is sent:

| `code`                   | Status | Means                                                     | What to do                                                                                   |
| ------------------------ | ------ | --------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| `rate-limited`           | 429    | This user's calls with the key are over its limit for now | Wait `retryAfterSeconds`, then call again; never retry sooner                                |
| `over-budget`            | 429    | The key's budget for the day or month is used up          | Stop calling and say the limit is reached; resume after `retryAfterSeconds`                  |
| `rate-limit-unavailable` | 503    | Boxel couldn't count the call, so it didn't send it       | Wait `retryAfterSeconds` and call again once                                                 |

Budgets reset at midnight UTC, and the monthly one on the 1st of the month,
UTC, so `retryAfterSeconds` on `over-budget` can be hours or days. The wait is
the error's `retryAfterSeconds`:

```gts
import { OperationsError } from '@cardstack/base/operations';

try {
  this.result = await this.load();
  this.limitReached = false;
} catch (err) {
  if (err instanceof OperationsError) {
    let wait = err.retryAfterSeconds ?? 60;
    if (err.code === 'rate-limited' || err.code === 'rate-limit-unavailable') {
      this.nextPollAt = Date.now() + wait * 1000; // back off, keep the last data
      return;
    }
    if (err.code === 'over-budget') {
      // Say the limit is reached, and poll again only once the budget resets;
      // the next successful load clears the message.
      this.limitReached = true;
      this.nextPollAt = Date.now() + wait * 1000;
      return;
    }
  }
  throw err;
}
```

A refusal through a workspace's key (an `{{apiKey}}` slot) never says whose
key it is or what its budget is; don't guess one in the message. Only the key's owner changes its limits, and should check
their vendor plan's own limit when they raise them.

## When the service rejects the key

An operation refused **`credential-rejected`** (424, "Credential rejected")
sends a key the service rejected: it answered 401 at the address the key is
sent to. The call that got the 401 did reach the service. From then on the
realm server holds that key back from that address, and refuses calls with
it there without sending them, except for **one call every 15 minutes or
so**, which it lets through as a retry. A retry the service accepts brings the
key back, and so does its owner replacing the key. The owner is told once,
and for a key shared into a workspace, so are the workspace's writers. The
refusal's message names the credential slot and the address. While a call
would be held back, `@context.keyReadiness` reads `credential-rejected` for it,
and `ready` again once the retry is due. This is a stored key's refusal; a
connection's has its own reasons, under [OAuth connections](#oauth-connections).

- **A card stops polling on its own** and says the service rejected the key,
  with a **Try again** button. A timer that keeps calling only collects the
  same refusal. A call the user starts after the interval (a click, or
  opening the card again) is the retry, so a key the service accepts again is
  picked up the next time the card is used. Read the refusal's `code`:

  ```gts
  import { OperationsError } from '@cardstack/base/operations';

  // in the component, around the operation call
  try {
    this.result = await this.load();
    this.rejected = false;
  } catch (err) {
    if (err instanceof OperationsError && err.code === 'credential-rejected') {
      this.rejected = true; // stop the polling loop; show the message
      return;
    }
    throw err;
  }
  ```

  ```gts
  {{#if this.rejected}}
    <p>The forecast service rejected your key.</p>
    <button type='button' {{on 'click' this.tryAgain}}>Try again</button>
  {{/if}}
  ```

- **The key is replaced in Boxel's secure window, from a Reconnect button.**
  Replacing the key clears the rejection at once, without waiting for a
  retry the service accepts, so show **Reconnect** beside Try again, and have
  it open the window with `mode: 'replace-key'`, naming the card and the
  operation as `enter-key` does. The card never names a key: the
  window finds the key from the user's approval of that operation and offers
  to replace it. When the slot is filled by a key someone else shared into the
  workspace, there is nothing for this user to replace, so the window says
  only the person who shared it can. It names that person to the workspace's
  direct writers, and tells anyone else to ask one of them. When no key is
  approved for the operation, it says there is nothing to replace. Don't open
  `enter-key` for this refusal: it adds a **new** key and leaves the rejected
  one in place. From a terminal, `boxel keys replace <name>` replaces it too.

  ```gts
  reconnect = async () => {
    let toolContext = this.args.context?.toolContext;
    if (!toolContext || !this.args.model.id) {
      return;
    }
    this.problem = undefined;
    try {
      await new OpenSecureWindowTool(toolContext).execute({
        mode: 'replace-key',
        cardId: this.args.model.id,
        operation: 'forecast',
        reason: 'The forecast service rejected your key',
      });
    } catch (e) {
      // e.g. a Boxel deployment that offers no secure window
      this.problem = e instanceof Error ? e.message : String(e);
    }
  };
  ```

  ```gts
  {{#if this.rejected}}
    <p>The forecast service rejected your key.</p>
    <button type='button' {{on 'click' this.reconnect}}>Reconnect</button>
    <button type='button' {{on 'click' this.tryAgain}}>Try again</button>
    {{#if this.problem}}<p role='alert'>{{this.problem}}</p>{{/if}}
  {{/if}}
  ```

  As for `enter-key`, the tool says only whether the window opened. The card
  learns the key works again the next time a call succeeds, so Try again after
  the window closes is the way to check.

- **In the AI assistant**, on an operation refused "Credential rejected", call
  `open-secure-window` once with `mode: 'replace-key'`, the card and the
  operation. In the same reply, tell the user which service rejected the key
  (the message names it) and that they replace it in the window that opens.
  Never ask for the key in the chat.
- A **403** from the service is not this refusal. It arrives as the
  operation's answer (`status: 403`), because a service also uses 403 for a
  missing permission on one resource or for a rate limit. Read the body.
