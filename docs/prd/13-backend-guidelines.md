# 13 · Backend guidelines

CI and the git hooks enforce these rules (15).

## 1. Stack

`uv.lock` has the exact versions.

| Area | Choice |
|---|---|
| Runtime | Python 3.14, in a uv workspace |
| API | FastAPI, Pydantic 2, pydantic-settings |
| Data | PostgreSQL with pgvector, SQLAlchemy 2.1 (async) with psycopg 3, Alembic |
| Background work | saq on Redis |
| Agents and models | Google ADK, its exact version held by `uv.lock`, and LiteLLM, pinned exactly |
| Lint and types | ruff; pyright, strict on `core`; import-linter (§5) |
| Tests | pytest with the anyio plugin, hypothesis, asgi-lifespan |

## 2. Structure and limits

- Code is grouped by **subject** (`core/lifecycle`, `core/risk`), not by layer.
- Database queries are in `core/db/repos/`, because only `core.db` may import SQLAlchemy. Routes are in `core/api/`, because only it may import FastAPI.
- A function is defined above the ones that call it.

| Rule | Limit |
|---|---|
| Lines in a module, without blanks and comments | **400**, copied code included |
| Complexity | 10 |
| Branches | 12 |
| Statements | 50 |
| Arguments | 6; group the rest in a model |
| Returns | 6 |

## 3. Facades

Domain code imports the standard library, pydantic and `core.*`. One module wraps each outside library (06 §1.1), and import-linter checks it.

| Need | Use | Not |
|---|---|---|
| A model | `core/llm`, by alias | `litellm`, a provider's SDK, or its model names |
| The agent framework | `core/agents/runtime` | `google.adk` |
| Data | Repositories in `core/db` | SQL in a service, or ORM objects outside a repository |
| HTTP | `core/http`; `inceptiq_sdk.http` in a plugin | `httpx`, or your own retry loop |
| A connected database | `inceptiq_sdk.sql`, with a checked `RowQuery` | A driver in a plugin, or SQL text from anyone |
| Background work | `core/queue` | `asyncio.create_task`, `BackgroundTasks` |
| Git, code index, code search | `core/workspace`, `core/indexer`, `core/codetext` | Running `git` elsewhere |
| Logs and traces | `core/logging`, `core/tracing` | `print`, `logging.getLogger`, `opentelemetry` |

**Everywhere:**
- **No silent fallbacks.** Bad configuration stops the app at boot.
- **A well-tested library** over your own retries, queues or caches.
- **No features nobody asked for.**
- **No vendor's name** in core code, prompts or tests.
- **No lists of words or verbs** standing in for a model's judgement.

## 4. Database

- One session per request, through the `DbSession` dependency. Jobs use `core/db.session_scope()`.
- **Repositories return pydantic models,** never ORM objects.
- **Every change to the schema is an Alembic migration,** and can be undone.
- `event` and `decision_event` are **insert only**.
- **Money is in whole cents,** never a float. Times are UTC with a time zone. IDs have a prefix (`CR-`, `Q-`, `D-`).
- Heavy graph queries are written in SQL, inside a repository, with an integration test.

## 5. Import contracts

`pyproject.toml` has them all. The main ones:

1. **Plugins depend only on the SDK,** and never import `core`, an HTTP library or a database driver.
2. **Core never imports a plugin.**
3. **A wrapped library** is imported only by its facade.
4. **Agents don't import each other.**
5. **Layers, from the top:** `core.api`, `core.cr`, `core.agents`, the domain services (`lifecycle`, `risk`, `knowledge`, `integrations`), `core.engine`, then `core.db` and the other facades.
6. **The SDK stands alone,** so a plugin installs without core.

A new plugin is added to every list of plugins there.

## 6. Testing

| Layer | What | Marker |
|---|---|---|
| **Unit** | Logic. No network, database or model. | *(default)* |
| **Property** | hypothesis, on the engine, the risk score and PROTOLAB's checks | *(default)* |
| **Integration** | A real Postgres, Redis and storage emulator. Each test is rolled back. | `integration` |
| **Plugin contract** | The SDK's test kit on recorded replies, with the network blocked | `contract` |
| **Live** | Real test accounts. Only when asked for. | `live` |
| **Evals** | Real models ([08](08-evals.md)). Only when asked for. | `eval` |

- **Coverage:** 90% for `core/engine`, `core/risk` and `core/lifecycle`, and 80% overall.
- **No sleeping.** Control the clock.
- **Invented data only.**

## 7. FastAPI

- `create_app()` builds the app, and connections open and close in its lifespan.
- One router per subject. Dependencies are `Annotated` aliases, such as `DbSession`, and check access in one place.
- `async def` only when awaiting something. Blocking work goes to a thread.
- Requests and responses have their own models, and refuse unknown fields.
- **Errors** are `application/problem+json` (RFC 9457), never with a stack trace.
- **No agent runs inside a request.** The API writes an event, queues a job and answers. The page then asks for the CR again until it is done.
- `Idempotency-Key` on creating a CR makes a repeat safe.
- **OpenAPI is the contract.** Each operation has a stable ID, and CI fails if the web app's types are out of date (12 §7).

## 8. Style

- pyright strict on `core/` and the SDK. An `Any` or an ignored error needs a reason.
- `pathlib`, dates with a time zone, `raise … from`, and no bare `except`. ruff checks them.
- A docstring on what others call. A comment says *why*, not *what*.

## 9. Debugging

Start from 16 §7. For the backend:
- `.vscode/` can start the API, the worker and the current test under a debugger.
- `pytest -x --lf -vv` runs what failed last, and `--pdb` stops there.
- `IQ_DB_ECHO=true` prints every SQL statement **with its values, tokens included**, so it only works in development.

## 10. Before a pull request

- [ ] `make check` passes.
- [ ] A new library has a facade, an import contract and a reason.
- [ ] A schema change has a migration and an integration test.
- [ ] New log events are listed in 16 §3, with no secrets or personal data.
- [ ] An agent change meets 14 §6.
