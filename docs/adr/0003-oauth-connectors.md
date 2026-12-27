# 0003 · OAuth connectors: one platform app per integration, one connection per project, tokens refreshed on use

**Status:** accepted · **PRD:** 04 §2–§3 and §6, 05 §2, 11 §4 · **Replaces** ADR 0002's connection storage and GitHub sign-in

## Context

Connecting a system should take one click: an admin signs in to it, approves the access, and everyone on that project can use it. A business never registers an app or pastes an app key. Tokens expire, so they are refreshed when used, or the user is asked to reconnect. Tokens never reach a browser, a log, an error or a model.

### What GitHub documents

| # | Fact |
|---|---|
| G1 | A user access token lasts **8 hours** and its refresh token **6 months**, only while the app keeps "User-to-server token expiration" on ([source](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/refreshing-user-access-tokens)). |
| G2 | **Refresh tokens rotate:** using one ends it and the old access token. |
| G3 | Exchange and refresh are one endpoint. A dead refresh token answers `bad_refresh_token` ([source](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app)). |
| G4 | A user token reaches only what both the user and the app can. |
| G5 | `GET /user/installations`, and the repos of each, list what the user can reach ([source](https://docs.github.com/en/rest/apps/installations?apiVersion=2022-11-28)). |
| G6 | `state` comes back from the authorize page, and is documented to pass through the install page ([source](https://docs.github.com/en/apps/sharing-github-apps/sharing-your-github-app)). |
| G7 | An `installation_id` in a return can be forged: check it with the user's token ([source](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/about-the-setup-url)). |

### What Anaplan documents

| # | Fact |
|---|---|
| A1 | An OAuth client exists only inside a tenant, is made by its security administrator, and has one grant type: authorization code or device ([source](https://help.anaplan.com/create-an-oauth-20-client-0984a799-a667-4e70-8759-a134be32f48c)). |
| A2 | Sign-in and token calls take JSON bodies, with the scope `openid profile email offline_access`. |
| A3 | The sign-in and API hosts differ by region ([source](https://support.anaplan.com/url-ip-and-allowlist-requirements-c8235c7d-8af2-413b-a9ff-d465978806b9)). |
| A4 | Access tokens last 2,100 s. Refresh tokens are non-rotatable (never expire) or rotatable (single use), per client ([source](https://help.anaplan.com/rotate-client-secret-357f0086-5752-435b-a5bd-5eb6797ffc3f)). |
| A5 | A workspace administrator's token reads every model in the tenant. |

## Decision

### 1. One platform app per integration, in the deployment's environment

- **`IQ_PLUGINS_ENABLED` is the only switch** (`github,jira`, or a JSON list). A plugin not in it has no routes, no tile action and no tools.
- Each enabled plugin reads its app from `IQ_PLUGIN_<ID>_*` at boot. A missing or unknown key stops boot and says which line to set or remove.
- `ConnectionConfig.mode` is always `live`; only the contract tests open recorded payloads.
- Businesses register nothing: they press Connect and sign in.

### 2. A connection belongs to one project

- **One row per project and plugin.** A second project connects again; nothing is shared.
- **The row is the connecting user's grant:** their account there, and who they are here.
- **Admins** connect, reconnect, disconnect, set the scope, and turn it on or off. **Everyone else on the project uses it.** Editors can sync.
- **One gate, `require_project`,** guards every route. Connections load only by project and plugin, so one project can't reach another's. A refusal answers 404.
- `account` and `tenant` are returned to admins only. A token is in no response.
- **The callback** has one registered address per plugin; the project travels in the cookie and the `state`.

### 3. Tokens: on the row, checked at each use

`core/integrations/tokens.py` has one function, `access_token()`:
1. More than 5 minutes left: return the stored token, with no lock.
2. Otherwise lock the row (`SELECT … FOR UPDATE`) and look again: another caller may have refreshed it.
3. Refresh in **one attempt of 10 s**, store what comes back, and commit.
4. **Refused, or the refresh token has expired:** mark the row `needs_reconnect` and raise `ReconnectNeeded`. The API answers 409 `reconnect_needed`; a job fails without a retry.

- **Why the lock:** a rotating refresh token works once, and the API and the worker both use it. It is the one transaction that spans a network call.
- **A 401 on a token we thought was fresh** earns one retry with that token marked as rejected.
- **Only a reconnect clears `needs_reconnect`.** It replaces the tokens and keeps the scope. Anyone on the project can ask an admin for one (`reconnect-request`).
- A timeout or a 5xx on refresh changes nothing.
- **No token in a database error:** the engine hides parameters, and a refused write names only the constraint.
- Tokens are stored in plain text in Postgres. Protect the database as you would the tokens.

### 4. GitHub: a GitHub App, read with the user's token

- **Connect starts at the app's install page** (`Plugin.connect_starts_at_install`), so a first connect and a reconnect both show the choice of repos. GitHub returns to the Setup URL with no code, so core sends the user once to authorize, which returns the code and our `state`.
- **Why not start at authorize:** GitHub skips that screen for a user who already approved the app, so a reconnect never offered the repos.
- **The app's settings:** the Setup URL is the callback address, "Redirect on update" is on, "Request user authorization during installation" is off, and token expiration stays on.
- **`state`** adds the stage and the origin to ADR 0002 §4's, so one made for one stage never passes another.
- **Resources** are every repo of every installation the user can reach (G5). **Health** is the same call: none left means failed.
- **A reply with no refresh token is refused:** we don't store a token that never expires.
- **Read-only:** Contents and Metadata, read.

### 5. Anaplan: the same pattern, authorization code only

- The client belongs to the deployment's own Anaplan tenant (A1), and is best registered as non-rotatable (A4).
- The device grant isn't built: a client has one grant, and it would be a second way to do the same thing.
- The screen shows the connected user and tenant before the scope step.
- Reading a model's structure needs a workspace administrator (ADR 0006 §8). The project's scope and a path allow-list keep every read inside the chosen models.

### 6. Schema

`connection` carries `project_id`, the two tokens and their expiries, `scope`, `enabled`, `sync`, `plugin_version`, `tenant`, and who asked for a reconnect. It is unique on project and plugin. `health` is `ok`, `failed` or `needs_reconnect`.

### 7. Settings

Every variable is in `.env.example`, and `docs/connectors.md` says how to register each app. Locally, `IQ_PUBLIC_URL` is optional: each request's own origin is used. Anywhere else it is required, and forwarded headers are never read.

### 8. What the screens cover

1. **The connection page** says who connected it and that access refreshes by itself. When it needs a reconnect, admins get a button and everyone else can ask.
2. **Each project's tiles** read: not connected, connected, reconnect needed, or not enabled here.
3. **GitHub's** hop to its install page comes back to the repo picker.
4. **Anaplan's** sign-in comes back to "Connected as …" before the model picker.

## Rejected

| § | Alternative | Why not |
|---|---|---|
| 1 | An app per business | They would have to register one. |
| 3 | Refresh without the lock | Two callers would spend one token, and the loser's connection dies. |
| 3 | A background refresh | More moving parts for no gain: a token is checked on every use. |
| 4 | Installation tokens from the app's private key | It puts a private key in the environment. |
| 4 | PKCE | The client is confidential and `state` is keyed by the server. |

## Consequences

- A connection reads **what the person who connected it can read.** If they leave that org, another admin must reconnect.
- Disconnecting deletes our tokens and revokes nothing at the vendor. The page says where to revoke.
- A reply lost during a rotating refresh can't be recovered: the next use asks for a reconnect.
- Not built: sealing tokens at rest, and membership per project.
