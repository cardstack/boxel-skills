# OAuth Clients & Connections (`connect` Mode)

## OAuth connections

Many services sign a person in through OAuth instead of handing out a key. Two
kinds of key carry it, and both live in the secure window like any other:

- An **OAuth client** is an app registered with the service: its client id and
  secret, its sign-in and token addresses, the permissions (scopes) it asks
  for and the API hosts it serves. Whoever registered it adds it in the secure
  window (`enter-key`, kind **Sign-in app (OAuth)**). Most clients are for people to sign
  in through; a `client_credentials` client gets tokens for itself, with no
  person signing in.
- An **OAuth connection** is one person's sign-in through a client. It is a
  personal key: it fills a `{{userKey}}` slot as a pasted key does, and its
  owner approves the operations that use it as for any key of theirs. The
  realm server mints a short-lived access token from it, reuses it until it
  is due, and refreshes it; no token reaches the app page, the card or the
  chat.

**A connection or a static key.** Prefer a connection when the service offers
OAuth: the user approves the permissions the client asks for on the service's
own page, can revoke
the sign-in there, and never handles a long-lived token. Use a static key when
the service only issues API keys. The card can't tell which fills its slot and
doesn't need to, unless only one of them works for the service: then declare
it with `keyKind` (`'oauth'` or `'static'`), and only a key of that kind can
be approved for the slot; see
[`card-operations-authoring`](../../card-operations-authoring/SKILL.md).

**What a slot looks like** for a connection is no different from a pasted
key: a `{{userKey}}` slot where the service expects its token. Whether to
write a slotted operation at all is governed by
[`card-operations-authoring`](../../card-operations-authoring/SKILL.md) §2 and
[What a stored key does](#what-a-stored-key-does): a slotted operation is
sent from an automation's run, and from a card, the
assistant or the CLI only when it is approved for interactive use. A
connection changes what fills the slot, not those rules. The slot reads:

```ts
@operation static profile = {
  base: 'callApi',
  label: 'Read your GitHub profile',
  url: 'https://api.github.com/user',
  headers: {
    accept: 'application/vnd.github+json',
    authorization: 'Bearer {{userKey}}',
  },
  output: bxl`{status: .status, login: .body.login}`,
} satisfies OperationDeclaration;
```

The declaration names no client, client id, scope or token address: the
window picks the client from the operation's destination.

**Opening connect mode.** Use the button from [From a card](#from-a-card) with
`mode: 'connect'` and the same card and operation, and a `reason` such as
"Pull Request Inbox signs in to GitHub to read your pull requests". Open it
when the operation is refused for the user's own key (as above) and the card
signs in rather than taking a pasted key. Connect mode always makes a **new**
connection; signing an existing one in again is its **Reconnect** button on
the user's key page in the secure window, which keeps its approvals. The window lists the clients that serve the operation's
destination — those shared into the workspace, or Boxel's own when the
workspace shares none for that service, then the user's own — each with the
permissions it asks for. When the list leads with the workspace's one client
for the service, or Boxel's one, or offers only one client, that client starts
out chosen; otherwise the user picks one. The user signs in with the chosen
client on the service's page; the service sends them back to the realm server, never
to the app. With no client to offer, the window says who can set one up.

**When a connection stops working**, a call through it is refused
**`credential-rejected`** (424) and nothing is sent. The
`OperationsError`'s `meta.reason` says why: `rejected` (the service no longer accepts the sign-in;
its owner reconnects from their key page), `needs-admin` (the client itself
was refused or is gone: its secret was rejected, or its share in the
workspace was removed or suspended; the client's owner or a workspace writer
fixes it) or `unavailable` (the service's token endpoint kept failing; a
later call may succeed). A stored key the service answered 401 to has no
`meta.reason`; `err.meta` is always there, so reading it is safe either way:

```gts
if (err instanceof OperationsError && err.code === 'credential-rejected') {
  this.rejected = true; // stop polling
  this.tryLater = err.meta.reason === 'unavailable';
  this.canReconnect = err.meta.reason === 'rejected'; // the connection's owner signs in again
  this.problem = err.detail ?? err.message; // names who fixes it
}
```

A call from a card or the assistant to an operation
approved for automations only never sees this refusal: it is refused
`interactive-use-not-approved` before any token is minted (see
[What a stored key does](#what-a-stored-key-does)).

**Sharing a client into a workspace.** A workspace writer registers one app
with the service, adds it in the secure window, and shares it into the
workspace with `share-key`, like any key. Connect mode then offers it to
everyone who can read the workspace, and each teammate signs in with their own
account. The client secret is stored once and nobody else sees it; replacing it
reaches every connection made through the client. Where the workspace shares
a client for a service, connect mode offers it in place of Boxel's own client
for that service; Boxel's clients for other services are still offered.

**Registering the app with the service** needs two things from its settings
there: the **callback (redirect) URL**, which is the realm server's
`/_oauth/callback` (for example `https://app.boxel.ai/_oauth/callback`),
since a service refuses a sign-in that returns anywhere it wasn't told; and,
for a GitHub App, an **installation** on the account or organization whose
repositories it reads, since a connection reaches only repositories the app is
installed on.

**From a terminal**, `boxel keys` adds a client, shares it into a workspace
and connects an account through it; registering the app with the service, as
above, comes first. The client secret is typed at a masked prompt in the
user's own terminal (or read from a file they name with `--key-file`), never
given as an argument or passed through the chat, and no command prints a
token. On a boxel-cli profile signed in with OAuth, each `boxel keys`
command asks the user to sign in in the browser and runs only in their own
terminal, never from yours. Who runs which command, and the browser sign-in
these need, are in
[`card-operations-authoring`](../../card-operations-authoring/SKILL.md) §2:

```bash
# Add the app you registered with the service, then share it in
boxel keys add forge-app --kind oauth-client --client-id <id> \
  --authorize-url https://forge.example/oauth/authorize \
  --token-url https://forge.example/oauth/token \
  --scopes read:user --api-host https://api.forge.example/
boxel keys share forge-app --realm <workspace-url> --as "Forge"

# What you can connect through: Boxel's own, yours, and the workspace's
boxel keys clients --realm <workspace-url>

# Sign in at the service in the browser; the result is your connection
boxel keys connect my-forge --client Forge --realm <workspace-url>
boxel keys connect my-github --client platform:github
```

`--api-host` names the API addresses the client serves, so the secure window
offers it for operations sent there. `connect` names a shared client by its
label with `--realm`, one of your own by its key name, and one of Boxel's as
`platform:<name>`. It opens the service's sign-in page and waits. The service
sends the browser back through the realm server's `/_oauth/callback` to a
page of Boxel's secure window, which asks the user to **Continue in the
terminal** and hands the sign-in back to the CLI; the CLI finishes it with
its own sign-in, so the browser needn't be signed in to Boxel. The command
ends once the connection is saved. Like a connection made in the secure
window, it doesn't by itself let an operation send it (see
[What a stored key does](#what-a-stored-key-does)).

**For GitHub, a card that only reads uses Boxel's app.** Boxel registers its
own GitHub App, **Boxel (read-only)**, which reads pull requests, code
(contents), checks, issues and repository metadata and can write nothing.
Where Boxel's deployment has it set up, connect mode offers it for
`https://api.github.com/` wherever no GitHub client is shared into the
workspace, so a card that only reads from GitHub needs no client of the
workspace's and no registration of its own. Its operations target
`api.github.com` with a `{{userKey}}` slot, and run as any slotted operation
does (see [What a stored key does](#what-a-stored-key-does)); the card's
Connect button opens connect mode. Each person signs in with their own GitHub
account and reads only what that account can.

**Each account installs Boxel's app once.** A GitHub App's sign-in reaches
private repositories only on accounts where the app is installed: the
person's own account as much as an organization. Without the install, those
private repositories answer as if they don't exist (an empty list, or 404).
The install is at `https://github.com/apps/boxel-read-only/installations/new`:

- **For their own repositories**, the person installs it on their personal
  account.
- **For an organization's**, a member picks the organization. Someone who
  can't install it there gets **Request**, which goes to the organization's
  owners (unless the organization has turned requests off), and an owner
  approves it once. That install covers every Boxel use of the app in the
  organization.

A card that lists repositories or pull requests and finds none should say so
and link there, rather than show an empty list as if there were nothing.

**Register your own GitHub App when the card writes** (comments, labels,
merges, issues), or reads something Boxel's app doesn't (organization
members, Actions), and share it into the workspace. A client shared into the
workspace takes Boxel's app's place in connect mode there. Make it a GitHub
App, not an OAuth App: an OAuth App's only scope that reaches private
repositories, `repo`, can also write to them, so every connection through it
could, while a GitHub App asks for exactly the permissions it needs.

Token endpoints are the realm server's alone: no `callApi` can send a
credential to one, so a card never refreshes or exchanges a token itself.
