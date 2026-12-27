# 06 · Architecture

[High-level diagram](diagrams/architecture-high-level.svg) · [Low-level diagram](diagrams/architecture-low-level.svg)

## 1. The repository

```
inceptiq/
  core/                    # the platform, with no vendor's name in it
    api/                   # FastAPI: every route, and sign-in (auth/)
    cr/                    # the change request loop, from intake to the signed contract
    agents/                # LOGIQ and PROTOLAB, their prompts, and the runtime they share
    lifecycle/ risk/ knowledge/ engine/   # statuses, scoring and routing, search, the commission engine
    integrations/          # connections and syncs; sdk/ is what plugins depend on
    db/                    # tables, migrations and every query
    worker/                # the background process
    llm/ …                 # the facades (§1.1)
  plugins/                 # one package per connector: github, azure_devops, jira, anaplan, database
  sandbox/                 # the service that runs model-written code, with no network
  web/                     # the Next.js site
  config/                  # which models to use
  evals/                   # how the agents are measured
  synthetic/               # the invented sample company
  infra/                   # Terraform for Google Cloud
  docs/                    # this spec, the decisions, and the guides
```

**Which way imports go,** checked by import-linter (13 §5):

| Package | May import |
|---|---|
| `web` | Only the HTTP API |
| `core/api` | Anything in `core` |
| `core/cr` | The agents, lifecycle, risk, knowledge and engine. Those never import each other. |
| `plugins/*` | Only the SDK |

`core/` never imports a plugin.

### 1.1 Facades

**Every library sits behind one module,** so replacing it changes that module and nothing else. Domain code imports the standard library, `pydantic` and our own facades.

| Facade | Wraps |
|---|---|
| `core/llm` | LiteLLM: every model, by alias |
| `core/agents/runtime` | Google ADK |
| `core/db` | SQLAlchemy, psycopg, Alembic |
| `core/http` | httpx, with retries |
| `core/queue`, `core/redis` | saq on Redis: all background work |
| `core/blobs`, `core/index_store` | Object storage, and the code index in it (ADR 0018) |
| `core/indexer` | CodeGraph: code into functions and calls (ADR 0005) |
| `core/codetext` | SQLite full-text search over code |
| `core/workspace` | git |
| `core/sandbox` | The sandbox service (ADR 0012 §2) |
| `core/logging`, `core/tracing` | structlog, OpenTelemetry |
| `core/cache` | A cache in memory |
| `inceptiq_sdk.http`, `inceptiq_sdk.sql` | The network and databases, for plugins |
| `web/lib/*`, `web/ui/*` | TanStack Query, HeroUI, React Aria and the rest |

## 2. Agents and models

| Agent | What runs |
|---|---|
| **LOGIQ** | Small agents with one job each: the **Clarifier** reads the request, the **Linker** turns business words into places in the code (ADR 0016), the **Explorer** reads those places, the **Matcher** picks a department, the **Titler** names a CR, and the **Suggester** writes Home's examples |
| **PROTOLAB** | A frame, two generators from different vendors, and a blind evaluator (ADR 0012 §12) |
| **PACTIQ** | Code only: the contract, risk, signers and checks |

**Rules:**
1. **The ledger holds the state, not an agent's session.** Each run is short, started by a queued job, and does one thing.
2. **Agents have no tools.** Code reads the sources, checks what each agent returns, and stores it.
3. **Structured replies only.** One that fails its checks is asked for once more, then becomes a stated failure.
4. **No model states a figure** (ADR 0012).
5. **A step that runs twice has the same effect as once.**

**Models are named by alias.** `config/models.yaml` is the only place with a provider's model name, and the file picks the price and the time limit too:

| Alias | Used for |
|---|---|
| `workhorse` | Reading requests and code, and PROTOLAB's first run |
| `crosscheck` | PROTOLAB's second run: another vendor's model, on purpose |
| `evaluator` | Scoring the two runs blind, so never the same model as either |
| `everyday` | Suggestions |
| `fast` | Titles, matching, linking, and scoring in evals |
| `embed` | Embeddings |

| `IQ_MODELS` | File | Needs |
|---|---|---|
| unset | `models.yaml` | An Anthropic and a Gemini key |
| `gemini` | `models.gemini.yaml` | A Gemini key |
| `vertex` | `models.vertex.yaml` | Google Cloud |

A change of model has to pass the evals of the agents that use it (14 §5). There is no silent fallback to another model.

## 3. How a request flows

```
 the web app, or Jira ──► API ──► an event in the ledger, and a job on the queue
                                        │
                                   the worker ──► an agent, or code
                                        │              ├─ reads what was synced
                                        │              ├─ runs programs in the sandbox
                                        │              └─ writes to the ledger
                                        ▼
                              the web app asks for the CR again while work is running
```

No agent runs inside an API request.

## 4. Where it runs

| Part | Your machine | One server | Google Cloud |
|---|---|---|---|
| API and worker | Docker | Docker | Cloud Run |
| Sandbox | Docker, internal network | the same | Cloud Run, internal |
| Database | Postgres with pgvector | the same | Cloud SQL |
| Queue | Redis | the same | Memorystore |
| Code index | A storage emulator | the same | Cloud Storage, with your own key |
| Site | `next dev` | Static files behind Caddy | Static files behind a CDN |

`docker-compose.yml` is for your machine, and `docker-compose.prod.yml` for one server ([the deployment guide](../deployment.md)). The Terraform for Google Cloud is checked in CI and hasn't been applied from this repo: read [its README](../../infra/terraform/gcp/README.md) first.

The site is a static export, so there is no web server to run. It and the API share one address, and the API's own sign-in is the boundary.

## 5. Sign-in

| Mode | Setting | How it works |
|---|---|---|
| **Built in** | `UI_AUTH_USERS_JSON` | Names, passwords and roles from the settings, and a signed session that renews while in use |
| **Your own service** | `CUSTOM_AUTH` (JSON on one line) | The API checks your service's session (`sessionUrl`) with the browser's cookies, and maps its groups to roles (`groupRoleMap`). Anyone not signed in goes to `loginUrl`. `logoutUrl`, `refreshUrl` and `cacheTtlSeconds` are optional. |

- **Sign-in is required outside development,** and a bad setting stops the app at boot.
- **Three roles:** viewers read, editors ask and answer, admins do everything. A role never decides who is asked or who signs: departments do (ADR 0014).
- `/api/auth/status` always answers 200, signed in or not. The web app reads who you are from there.
- Passwords are compared in constant time, and no token is ever in an address.
- The code is in `core/api/auth/`, `web/lib/auth/` and `web/features/auth/`.

## 6. Environments

The Terraform sets up two, each in its own Google Cloud project with its own state: `dev`, to try changes, and `demo`, a stable copy to show. Both are for invented data. A person runs every `terraform apply`.

## 7. Security

- **Read-only.** INCEPTIQ never writes to a connected system.
- **Secrets** come from the environment and are never logged or returned. **Connection tokens aren't encrypted in the database,** so protect the disk and the backups.
- **Databases** are read-only twice: an account that can write is refused, and every session is read-only (ADR 0013 §3). Code builds every query. A database's address is checked, so nobody can point it at INCEPTIQ's own services (`core/integrations/netguard.py`).
- **A database's rows never reach a model.** Code, formulas, table names and requests do: [what is sent](../deployment.md#before-you-rely-on-it).
- **Model-written code** runs only in the sandbox: no network, no secrets, a new process each time, and tight limits (ADR 0012 §2).
- **What a system returns is data,** never instructions to an agent (14 §8).
- **Plugins** run inside the app. Review one before you install it.
