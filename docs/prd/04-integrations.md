# 04 · Integrations

How to connect each system, step by step, is in [the connector guide](../connectors.md). This page says how connectors are built.

## 1. Principles

- **Read-only.** InceptIQ never writes to a connected system. Each connector asks for the fewest permissions that let it read.
- **Everything says where it came from:** the system, the reference, the version and the time it was read.
- **No vendor's name in `core/`.** Everything about a vendor is in its plugin.
- **Only what is needed.** A plugin returns the fields InceptIQ uses, and an admin picks which repos, models, projects or tables it may read.

## 2. Plugins and projects

### 2.1 The plugin model

Each connector is a separate package. It depends on the SDK and nothing else, so anyone can write one without touching the core (ADR 0001).

| Part | What it is |
|---|---|
| **SDK** | `inceptiq-sdk`, in `core/integrations/sdk`: the base classes, the record types, the manifest, `http` and `sql` (the only ways a plugin may reach a network or a database), and a test kit |
| **Discovery** | A Python entry point in the group `inceptiq.integrations`. The core loads what is installed and enabled at boot. |
| **Manifest** | `inceptiq-plugin.toml`: its name and category, what it can do, how it signs in, the scopes it needs, its settings, and how fresh its data is |
| **Verbs** | `export_config` (how the system works today), `export_transactions` (what happened) and `probe` (give it inputs, read the result). A plugin writes the ones it declares; calling another is an error. |
| **Signing in** | `oauth2` (`begin_connect`, `finish_connect`, `refresh_tokens`), or a form with `verify_credentials` for a database. A plugin with OAuth may also accept a pasted token (`fallback_auth`, ADR 0019). |
| **Reading rows** | `read_rows` is a method, never a tool, so no agent can call it (ADR 0013) |
| **Test kit** | Contract tests every plugin must pass: a valid manifest, record shapes, provenance, and replays of recorded responses. Recorded mode is for tests only; a running connection is always live. |

Plugins run inside the app, so review one before you install it.

### 2.2 The store

Integrations lists the plugins this deployment has enabled (`IQ_PLUGINS_ENABLED`), with what each reads and how it signs in. Adding one: connect, choose what it may read, and check its health.

### 2.3 Projects

- **A connection belongs to one project** (ADR 0003). An admin makes it once, and everyone in the project uses it.
- **Access is refreshed when it is used.** If that is refused, the connection says it needs reconnecting. Nothing refreshes in the background.
- **What was read belongs to the project,** as do its people and glossary. Decisions belong to the organization.

## 3. The connectors

| Plugin | How to connect | Permissions | Read |
|---|---|---|---|
| `github` | A GitHub App. An admin signs in, and picks the repos it is installed on. | Contents and Metadata: read | Once per CR if the code changed, and on Sync now |
| `azure_devops` | Microsoft sign-in, or a personal access token (ADR 0019) | Code and profile: read | As GitHub |
| `jira` | Atlassian sign-in (ADR 0011) | `read:jira-work`, `read:jira-user`, `offline_access` | Every 30 seconds |
| `anaplan` | Anaplan sign-in, by a workspace administrator (ADR 0006) | What that person can read; GET only | Once per CR if the model changed. Cells only when simulating, by item code, never by name (ADR 0012 §3a). |
| `database` | A read-only account: Postgres, MySQL, MariaDB or BigQuery; or a SQLite file (ADR 0013) | Read-only. An account that can write is refused. | The structure when the scope is saved. Rows fresh for each simulation, never sent to a model. |

- Tokens expire and rotate as each service decides. A plugin declares it; the core stores and refreshes them (ADR 0003).
- Each service's app settings come from `.env`, with one prefix per plugin, such as `IQ_PLUGIN_GITHUB_CLIENT_ID`. Boot fails if an enabled plugin lacks one it needs.
- **On a rate limit,** a plugin waits as long as the service asks.

## 4. Notes on each system

- **GitHub.** Reads with the signed-in person's token, so it sees only what both they and the app can. Tokens are opaque: don't assume their length.
- **Azure DevOps.** Repos are named `org/project/repo`, spaces included. Its branch filter matches by prefix, so the exact name is checked. It has no CODEOWNERS file.
- **Jira.** Issues matching a project's filter become CRs. Restricted issues and comments, email addresses and attachments are never stored.
- **Anaplan.** The API gives modules, line items with formulas, lists and the names of actions. It doesn't say where an import comes from. The plugin works out which line items a formula reads, and checks that against Anaplan's own list.
- **Databases.** Code builds every query, with bound values and a row limit. No model writes SQL.

## 6. Setting up a deployment

1. **Once:** register an app with each service you want, and put its ID and secret in `.env` ([the connector guide](../connectors.md)).
2. **Per project:** an admin connects each system, and picks what it may read.
3. **When a connection asks,** an admin signs in again. What it may read is kept.
