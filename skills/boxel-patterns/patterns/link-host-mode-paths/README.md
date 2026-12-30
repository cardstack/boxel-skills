---
validated: source-proven
---

# link-host-mode-paths — Route clean external URLs (`/`, `/about`, `/blog`, `/pricing`) to cards via `realm.json`

**What this gives you:** Configure a realm so visitors hitting `https://your-host.com/about` (or `/blog`, `/pricing`, anything you choose) see a specific CardDef instance — instead of the underlying `<host>/MyCard/abc-123` ID-based URL. Driven entirely from the realm config card at `/realm.json`; no code changes on the consuming cards.

**When to use:** Any time a *published* realm is the public face of an app — marketing sites, blogs, portfolios, documentation, app-card homes that need a memorable URL bar. The user-facing URL becomes a curated path you control; the underlying cards keep their natural ID-based URLs internally.

**The insight:** Boxel's realm-server reads `hostRoutingRules` off the indexed `RealmConfig` card on every host-mode request. When the requested path matches a rule, the server rewrites `cardURL` server-side (so prerendered HTML, scoped CSS, and head fragments come from the *target* card), and the same routing map is injected into `@cardstack/host/config/environment` so the SPA's `index` route resolves the path synchronously post-hydration via `hostModeService.resolveRoutedPath()`. The pages don't know they're routed — they're plain CardDef instances, each free to be moved or renamed without breaking links because the public URL is decoupled from the card id.

A **same-realm guard** at read time enforces that `instance` points to a card in the same realm: a malicious realm owner can't point `/pricing` at a private realm's card and surface its prerendered HTML through their public URL.

## The `realm.json` shape

`realm.json` is a card instance of the base `RealmConfig` CardDef. Routing rules live in the `hostRoutingRules` field. Because each rule's `instance` field is `linksTo(CardDef)`, the actual link targets sit under `relationships` keyed by field path — **not** inline in `attributes`:

```json
{
  "data": {
    "type": "card",
    "attributes": {
      "cardInfo": { "name": "My App Realm" },
      "hostRoutingRules": [
        { "path": "/" },
        { "path": "/about" },
        { "path": "/blog" },
        { "path": "/pricing" },
        { "path": "/whitepaper" }
      ]
    },
    "relationships": {
      "hostRoutingRules.0.instance": {
        "links": { "self": "./Home/index" }
      },
      "hostRoutingRules.1.instance": {
        "links": { "self": "./AboutPage/about" }
      },
      "hostRoutingRules.2.instance": {
        "links": { "self": "./BlogIndex/blog" }
      },
      "hostRoutingRules.3.instance": {
        "links": { "self": "./PricingPage/pricing" }
      },
      "hostRoutingRules.4.instance": {
        "links": { "self": "./WhitePaper/launch-2026" }
      }
    },
    "meta": {
      "adoptsFrom": {
        "module": "@cardstack/base/realm-config",
        "name": "RealmConfig"
      }
    }
  }
}
```

After publishing the realm at `https://my-app.com/`, the URLs above become live:
- `https://my-app.com/` → renders the `Home/index` card
- `https://my-app.com/about` → renders the `AboutPage/about` card
- `https://my-app.com/blog` → renders the `BlogIndex/blog` card
- (etc.)

Each rule's `instance` accepts:
- A **relative** reference (`./BlogIndex/blog`) — recommended; portable across realm URL changes.
- An **absolute** URL within the same realm.

Cross-realm references are silently filtered at read time. The realm-server logs a warning when this happens.

## Public asset paths

There is no magic `$realm` template variable. When card code needs its model's realm, import the canonical `realmURL` Symbol from `@cardstack/runtime-common` and read `this.args.model?.[realmURL]?.href`; never substitute `Symbol.for('realmURL')`.

That model realm is not automatically proof of the anonymous public asset origin. A raw FileDef `<img src>` can retain an authenticated source-realm URL in prerendered HTML. Keep the FileDef relationship so publication copies the file, but render raw public assets through a verified published URL or root-relative mount path. Root-relative mount paths are safer than `./assets/...` when both trailing-slash and no-trailing-slash page URLs are served.

## End-to-end request flow

When a visitor hits `https://my-app.com/blog`:

1. **Realm-server** (`packages/realm-server/handlers/serve-index.ts`) receives the GET.
2. Calls `realm.getHostRoutingMap()` → reads the indexed `RealmConfig` card's `hostRoutingRules`, resolves relative refs to absolute URLs, drops cross-realm entries via the same-realm guard.
3. Finds rule for `/blog` → rewrites `cardURL` to `https://my-app.com/BlogIndex/blog`.
4. Fetches the prerendered isolated HTML, head, and scoped CSS for the *target* card.
5. Injects them into the index.html response. The `@cardstack/host/config/environment` meta tag is per-request rewritten with `hostRoutingMap` — each rule's path prefixed with the realm's mount pathname so the client side sees direct-equality paths.
6. Visitor's browser hydrates the Ember SPA.
7. SPA's `index` route catches the path (`/blog`), calls `hostModeService.resolveRoutedPath('/blog')`, which checks `config.hostRoutingMap` and returns the target card id.
8. SPA loads the target card from the store; no flash, no network roundtrip — the prerender already painted it.

The server-side rewrite is what makes the first paint correct. The client-side `resolveRoutedPath` is what keeps client-side navigation (back/forward, in-app link clicks) consistent.

## Authoring workflow

Three steps:

1. **Build the page cards** as normal CardDefs. No special interface, no markers — just regular cards. Most page cards want `prefersWideFormat = true` and a brand-driven `cardTheme` (see [`theme-first-workflow`](../theme-first-workflow/README.md)).
2. **Save them in the realm** with stable, human-readable ids (e.g. `Home/index`, `BlogIndex/blog`). The id forms the relative reference under `hostRoutingRules.<i>.instance.links.self`.
3. **Edit `realm.json`** (or use the in-app realm config editor) to add the rules. Save. The realm indexes the change and the routing map is live on the next request.

Editing `realm.json` directly is the boxel-cli path:

```bash
npx boxel realm pull <realm-url> ./my-realm
# edit ./my-realm/realm.json
npx boxel realm push ./my-realm <realm-url>
```

The in-app path is the realm config editor (the UI guard in CS-10052 enforces same-realm `instance` selection so you can't point at a private realm by mistake).

## Common configurations

**Single-page marketing site:**
```json
"hostRoutingRules": [
  { "path": "/" }
]
```
With `hostRoutingRules.0.instance.links.self = ./Home/launch-page`. The entire site is one card at one URL.

**Multi-page app card (recommended starting shape):**
```json
"hostRoutingRules": [
  { "path": "/" },
  { "path": "/about" },
  { "path": "/pricing" },
  { "path": "/contact" }
]
```
Each path → a dedicated CardDef instance. Add a nav bar to each page (or to a shared layout card composed in via `<@fields.layout />`).

**Blog with index + posts:**
```json
"hostRoutingRules": [
  { "path": "/" },
  { "path": "/blog" }
]
```
The blog post pages are accessed via their card URLs (e.g. `/BlogPost/welcome-to-2026`) — you don't need a rule per post. The `/blog` rule renders the index card (which uses `@context.searchResultsComponent` to list posts). Individual post pages still have card-id-based URLs. To give each post a clean address, add one dynamic route (see below).

**A clean address per post (one dynamic route):**
```json
"hostRoutingRules": [
  { "path": "/" },
  { "path": "/blog" },
  {
    "path": "/blog/:slug",
    "type": { "module": "./blog-post", "name": "BlogPost" },
    "match": { "slug": ":slug" }
  }
]
```
`/blog/welcome-to-2026` serves the `BlogPost` whose `slug` field is `welcome-to-2026`. A route with a `:name` segment is a dynamic route: it has no `instance`, and all its keys are in `attributes`. The forms, the rules and a worked example are in [`link-host-mode-dynamic-routes`](../link-host-mode-dynamic-routes/README.md).

**A custom 404 page:**
```json
"hostRoutingRules": [
  { "path": "/" },
  { "path": "/blog/:slug", "card": "./BlogPost/:slug" },
  { "path": "404", "card": "./NotFound/lost" }
]
```
A rule whose `path` is `404` is not an address. It names the page a visitor gets when a path serves nothing: the server answers with status 404 and shows the card that `card` names. Three steps:

1. Build the page as a normal card, with its own isolated template (a message, a link back to `/`).
2. Save it in the same realm with a stable id (`NotFound/lost`).
3. Add the rule. `card` is the card's id as a string, relative to the realm. It is in `attributes`, with no entry in `relationships`.

Without a `404` rule, the visitor gets the platform's plain "404 This page could not be found" screen.

**A custom error page:**
```json
"hostRoutingRules": [
  { "path": "/" },
  { "path": "/blog/:slug", "card": "./BlogPost/:slug" },
  { "path": "404", "card": "./NotFound/lost" },
  { "path": "500", "card": "./SiteError/oops" }
]
```
A rule whose `path` is `500` names the page a visitor gets when the page's card failed to render (the card is in an error state in the index, for example because its module has an error). The server answers with status 500 and shows the card that `card` names, at the address the visitor opened. The steps are the same as for the 404 page. Keep this card simple, with no links to other cards and no queries, so that it cannot fail for the same cause.

Without a `500` rule, the visitor gets the platform's own error view, and the status stays as the server sends it for any page.

## Gotchas

- **A fixed route is one literal path.** A rule with an `instance` cannot have a `:name` segment; the server drops it. One route for many cards (`/blog/:slug`) is a dynamic route with a different shape: see [`link-host-mode-dynamic-routes`](../link-host-mode-dynamic-routes/README.md). There are no wildcards (`/products/*`) and no regular expressions in either.
- **Same-realm only.** The `instance` reference must resolve to a card in the realm whose `realm.json` declares the rule. Cross-realm references are dropped at read time with a warning. Reason: a malicious realm owner could otherwise point `/pricing` at a private realm's card and surface its prerendered HTML through their public URL.
- **Public permissions required.** Host-mode routing only applies when the realm is reachable by anonymous visitors. A non-public realm 401s before the routing-map lookup happens (`serve-index.ts` checks `hasPublicPermissions(routedRealm, ...)` first).
- **Card must be saved.** `instance` is `linksTo(CardDef)`, which needs an id. Unsaved drafts won't route.
- **Trailing-slash handling has a recent fix** (commit `3e167af246`). If you're seeing `/blog/` route correctly but `/blog` not, make sure your boxel deployment is at or past 2026-05-21.
- **The routing map is read from the indexed searchDoc.** A rule added to `realm.json` doesn't take effect until the realm re-indexes that file. `npx boxel realm push` triggers it; if you edit via the in-app editor, the save handles indexing.
- **`404` has no leading `/`.** `"path": "404"` names the 404 page. `"path": "/404"` is a usual route for the address `/404`, and it does not set the 404 page. The same holds for `500` and the error page.
- **The card of a 404 or 500 page is in the same realm, and visitors must be able to read it.** The server drops a `404` or `500` rule whose `card` is in another realm, that has a query or a hash in `card`, that sets `instance` or another form, or that comes after an earlier rule for the same page. Child `routes` of such a rule are dropped. A card that a visitor who is not signed in cannot read is not sent as stored HTML.
- **The 404 status needs a route that matched.** The server answers status 404 when a route matched the path and found no card (`/blog/no-such-post` above). A path that no route matches answers 200, and the browser then shows the 404 page's card.
- **The 500 page is for the page's own card.** The server answers 500 only where the visitor may read the failed card; a card the visitor cannot read is answered as before. A card that fails after it opens on top of the page (a stacked card) keeps the platform's error view, and a stacked card that is not found keeps the platform's not-found view.
- **Keep fixed paths unique.** When two fixed rules share a path, the server keeps the first and drops the other.
- **No fallback chain.** If no rule matches the path, the request falls through to the standard card-URL resolver (`<host>/<path>` interpreted as a card id). For a published site, that usually means a 404. Add a `path: "/"` rule explicitly even if you don't think you need it — without it, the bare host URL renders the workspace's default index card, which is rarely what a marketing site wants.
- **Default-index prerender opt-in.** The default `RealmConfig` includes `includePrerenderedDefaultRealmIndex: false` — the workspace's default index card's isolated HTML is skipped on indexing to save wall-clock. Routed sites can leave this off (the routed `path: "/"` rule supplies the home card directly). Set to `true` only if you actually serve the default index card as `/`. Both default index cards are recognized here, `Workspace` and the older `CardsGrid`, so the flag behaves the same whichever your workspace adopts.

## Source

- Realm config CardDef: `packages/base/realm-config.gts` → `RoutingRuleField` + `RealmConfig.hostRoutingRules`.
- Realm-server read path: `packages/runtime-common/realm.ts` → `getHostRoutingMap()`. Resolves relative refs, drops cross-realm refs.
- Server-side request rewrite: `packages/realm-server/handlers/serve-index.ts` → matches the path against the routing map, rewrites `cardURL`, and injects the host-prefixed map into the config meta tag.
- Client-side hydration path: `packages/host/app/services/host-mode-service.ts` → `hostRoutingMap` getter + `resolveRoutedPath()`; called from `packages/host/app/routes/index.gts`.
- Tests / fixtures: `packages/realm-server/tests/realm-routing-test.ts` (the test fixture is the cleanest concrete example of the `realm.json` shape).
- Key commits:
  - `3c01ee3db4` *Add host mode routing from realm.json (#4709)* — the main one
  - `7f5c8e4ca0` *Simplify host routing rules to URL-only references*
  - `3e167af246` *Fix host mode routing without trailing slash (#4915)* — recent fix

## Local development / preview

Host mode normally only applies on `*.boxel.host` (or whatever the deployment's host-mode origin is). For local realm development:

- Run `npx boxel realm push` to land the `realm.json` update into the realm-server's index.
- Visit `https://<realm-url>/_path/` in the operator UI to confirm the rule resolved (the URL bar will show the routed-to card id).
- The full host-mode UX only kicks in when the realm is actually published (or when `config.simulatingHostMode` is on, which is a host-app dev flag).

For end-to-end test coverage, see `packages/matrix/tests/host-mode.spec.ts` — the spec exercises the published-realm path with realm-json routes.

## Publishing the workspace

Answer a user's question about putting a workspace online from here, in plain words with the next step. The workspace's owner publishes; the assistant can't. (Where host URLs are on, the Boxel app's assistant can mount the workspace at a host URL instead: `boxel-environment`'s *Questions about using Boxel*.) Publishing is in Host mode, which the user opens from the mode menu. Host mode shows the workspace as visitors will see it, so it is also where to check the site before publishing. There, **Publish Site** opens a dialog, "Where to?", with a checkbox for each place the workspace can go, and **Publish to selected domains** publishes to the ones checked:

- **Your Boxel Space:** `<username>.boxel.space/<workspace>`. Dots in the username become hyphens (`first.last` → `first-last.boxel.space`), and `<workspace>` is the last part of the workspace's URL, in lower case, not its display name.
- **Unlisted Link:** an address with a random path, for sharing with people who have the link. Until it is published, **New link** picks a different path.
- **Custom Site Name:** a name the user claims, at `<name>.boxel.site`. The dialog says whether the name is free.

Each place has its own **Unpublish**.

**What a visitor sees.** At the root of the site, the workspace's index card. To put a different card at `/`, or cards at paths like `/about`, the workspace's `hostRoutingRules` map paths to cards, as this pattern describes above.

**A published site is a copy.** It doesn't change when the workspace does. After editing, publish again: the button reads **Republish Site** once the workspace has been published.

**A domain of the user's own isn't supported for publishing.** Say so, and offer a `boxel.site` name instead. Don't describe DNS steps. Where host URLs are on, a custom domain works only when the deployment has set it up for the workspace.

**What stops or spoils a publish.** The dialog warns about the first three before publishing:

- **Cards that failed to index.** The dialog warns that the workspace can't be safely published. You can help: find and fix them.
- **Routing rules that point at a card that no longer exists.** Visitors to those paths get "page not found". Fix or remove the rule in the workspace's `hostRoutingRules`.
- **Private dependencies.** A card that uses a definition or a card from a workspace visitors can't read renders with errors on the published site.
- **Host isn't in the mode menu.** The workspace can't be published: it is itself a published copy (publish from the workspace it was copied from), or a shared system workspace.

From a terminal, `npx boxel realm publish <source> <published>` and `realm unpublish` do the same.

## See also

- [`link-host-mode-dynamic-routes`](../link-host-mode-dynamic-routes/README.md) — one route for many cards: `:name` segments, card id templates, field matches, nested routes, redirects that copy values.
- [`app-card-home-with-search`](../app-card-home-with-search/README.md) — the Home card pattern that pairs naturally with a `/` route. Build your Home CardDef first, then add the routing rule.
- [`theme-first-workflow`](../theme-first-workflow/README.md) — every routed page card wants a brand-driven theme.
- [`show-card-list-with-views`](../show-card-list-with-views/README.md) — for the index card of a `/blog` route.
- [`integrate-capture-card-format`](../integrate-capture-card-format/README.md) — auto-generate Open Graph images for each routed page (use the rule's target card id as the capture subject).
- The base CardDef: `@cardstack/base/realm-config` (`RealmConfig` + `RoutingRuleField`).
