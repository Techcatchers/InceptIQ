# 0002 · Business profile, the database, and connecting a system

**Status:** accepted. [ADR 0003](0003-oauth-connectors.md) replaced how a connection is stored and how GitHub signs in; [0005](0005-code-index.md) and [0018](0018-code-index-on-object-storage.md) replaced how code is indexed. This page describes what still holds.
**PRD:** 03 §1, 04 §1–§3, 05 §2 and §6, 06 §1 and §5, 13 §2–§7, 16 §3

## Context

A business creates its profile, connects a system such as GitHub, and chooses what InceptIQ may read. Real logins must map to people and departments. Systems of record are read-only, and `core/` names no vendor.

## Decision

### 1. `core/db`: SQLAlchemy async, psycopg 3 and Alembic

- **Only `core.db` imports SQLAlchemy.** The ORM is in `models.py`, repositories in `core/db/repos/` return the pydantic models in `rows.py`, and only `core.api` imports FastAPI.
- **One URL for both:** `postgresql+psycopg://` works sync and async, so migrations use the app's `DATABASE_URL`. Compose runs them once, before the API and the worker.
- **Keys** are UUIDv7. `node.id` is a `bigint`. Change requests, questions and decisions have readable prefixed IDs. Every table has `org_id`, or reaches it through its project.
- **The first tables:** `org` (one row per deployment), `project`, `person`, `connection`, and the graph's `node` and `edge` (PRD 05 §2).

### 2. Business profile

- **One org per deployment.** `PUT /api/org` creates it. Every signed-in user sees every project.
- **The logo is a column:** PNG, JPEG or WebP, at most 256 KB. No SVG, which can carry script.
- **A login becomes a `person`** when the org is created (every user in `UI_AUTH_USERS_JSON`, so an admin can map colleagues before they sign in) or on first sign-in.
- **Who wins:** the access role always mirrors sign-in. Departments and identities belong to the profile (ADR 0014).
- **`identities`** links a person to their login in a connected system, or their email, which is matched to commit authors by its hash.

### 3. The seam: generic code in core, vendor code in the plugin

- **`inceptiq_sdk/connect.py`** defines what a plugin answers: begin and finish a connect, list resources, and hand over a checkout. None of these is a verb, so none becomes an agent tool.
- `validate_plugin` requires the connect calls together or not at all.
- **`core/integrations/service.py`** owns the connect flow, and `sync.py` the sync job.
- A connection is per stored row, not per plugin. The registry reopens one whose row changed.

### 4. The connect flow

1. **Start.** Core makes a nonce, kept in a 10-minute, http-only cookie, and a `state`: an HMAC over the nonce, the user, the plugin and the project, keyed by a secret only this deployment knows. A nonce-keyed HMAC isn't enough, since someone who plants the cookie knows its nonce.
2. **The vendor** asks the user to approve and choose.
3. **Return.** Core recomputes the `state` and compares it in constant time **before exchanging any code.** Wrong or missing: nothing is exchanged. Without this, an attacker's code would attach their account to the victim's org.
4. **Verify.** The code is exchanged in one attempt, since it works once. An ID in the return address is only a hint, checked with the user's own token.
5. **Store,** then send the user to choose the scope.

- **No database transaction is held across a vendor call.**
- **Logs never carry the callback's query.** Core logs one line per request with the route's template, status and duration.
- **Health** is checked when an admin opens the page, and before a sync.

### 5. Plugin HTTP: `inceptiq_sdk/http.py`

- The only module plugins may use for HTTP. It wraps httpx and tenacity.
- **It never follows a redirect.** A 3xx raises `UpstreamError`.
- **It retries** request errors, 429, 502–504, and a 403 that is a rate limit. It waits for `Retry-After`; else, only at the primary limit, for the reset; else backs off with jitter, and at least 60 s for a 429 or 403.
- **A wait over 60 s raises `RateLimited` at once** instead of sleeping. A 401 raises `AuthError`.
- **Errors never quote a response body or a query string.**

### 6. A project's scope

- The scope is everything granted, or named resources. What is read is the scope **and** the grant, worked out on every read.
- **When access shrinks, nothing narrows silently and nothing is deleted.** A missing resource shows red until an admin restores it or takes it out of the scope.
- With everything granted, the scope follows the grant. A renamed repo shows as missing.

### 7. Background jobs, git and what is stored

**The queue.** `saq` on Redis runs all background work. `core/redis.py` and `core/queue.py` are the only importers of `redis` and `saq`. A job has a key, so one repo never syncs twice at once; it retries only what may pass on its own (a rate limit, an upstream error), and a sweep re-queues a job whose worker died. A sync writes its status and counts on the connection.

**The sync.** The plugin resolves the default branch's commit and hands over a `Checkout`; core clones, indexes and loads (ADR 0005, 0018). An unchanged commit ends the job.

**Git safety** (`core/workspace.py`, the only module that runs git):
- the token goes only through the process environment, never in a URL, an argument or a file;
- the environment is built from scratch, with no system or global git config and no prompts;
- hooks, symlinks, submodules, redirects and every protocol but HTTPS are off;
- a repo can't supply its own index, and CodeGraph's database is opened read-only with untrusted schema off.

**What is stored:**

| Source | Stored as |
|---|---|
| Files | `file` nodes, with a year's commits, authors and fix commits |
| Classes, functions and other symbols | `symbol` nodes with their path and lines |
| Calls, inheritance, containment, imports | edges |
| CODEOWNERS, and each file's top author | `person` or `team` nodes, and `owns` edges that name their basis |

- **`fix_commits`** counts commits typed `fix`, `hotfix` or `revert`. When fewer than half the commits follow the convention it is null, not 0.
- **Commit authors' emails are never stored,** only their SHA-256 and display name.

### 8. Registering a GitHub App

See `docs/connectors.md`.

### 9. Access and read-only

- **Admins** connect, reconnect, disconnect and set the scope. Editors can press Sync now.
- **A public app is safe to leave open:** an installation does nothing until an admin here connects it, and only installations that admin can reach are read.
- **Read-only, twice:** the app asks for no write permission, and `writeback` isn't written, which the contract test checks. Disconnecting never calls the vendor.
- **No token reaches a model or a browser.**

## Rejected

| § | Alternative | Why not |
|---|---|---|
| 1 | A repository in each domain package | It would import SQLAlchemy outside the facade. |
| 2 | Create a person only on first sign-in | An admin couldn't map a colleague who hasn't signed in yet. |
| 4 | An OAuth App | It can't limit access to selected repos. |
| 4 | Trust the callback's `installation_id` | It can be forged. |
| 7 | A tarball per sync | It downloads everything each time, and `git log` is free. |
| 7 | The plugin runs git | It isn't vendor-specific, and the token would reach more code. |
| 7 | `arq`, or plain redis-py | `arq` pins an old client; the other means writing retries, duplicate keys and recovery by hand. |

## Consequences

- Two definitions with one qualified name in a file collapse into one node.
- The email hash is unsalted, so someone who already knows an address can confirm it.
- On a fork, most authors belong to the original project and match nobody.
