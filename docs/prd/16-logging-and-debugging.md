# 16 · Logging and debugging

## 1. Principles

- **One line per thing that happened,** with a name from §3, through `core/logging.get_logger` or `web/lib/log.ts`. Lint refuses `print` and `console`.
- **Logs say what happened. Traces say how long it took and what it cost.**
- **No secrets, and nothing that names a person.** No prompt, reply, request text or record either.

Logs go to standard output: `IQ_LOG_FORMAT=json` for one JSON object per line, or `console` to read them yourself. Your platform collects them. InceptIQ sends them nowhere.

## 2. What a line has

| Field | Example | |
|---|---|---|
| `timestamp`, `level` | `2026-11-24T09:41:07Z`, `info` | |
| `event` | `cr.status_changed` | From §3 |
| `cr_id`, `run_id`, `trace_id` | `CR-1042` | Added to every line inside a job, where there is one |
| `project_id`, `connection_id`, `question_id`, `decision_id` | | IDs only |
| `duration_ms` | `842` | For work that takes time |
| `outcome` | `ok`, `error`, `retry`, `skipped`, `denied` | |
| `error` | `{"kind": "timeout"}` | The kind, never the message, which can quote a prompt or a value |
| `http` | `{"method", "route", "status"}` | The route's pattern, never the address |
| `attrs` | `{"kept": 4, "dropped": 1}` | Small counts and flags |

## 3. Event names

Use a name from a family below, and add a new one here first.

| Family | Events |
|---|---|
| `app`, `http`, `auth` | `app.started` · `http.response`, one per request · `auth.vendor.refresh_failed` |
| `cr.*` | `received`, `status_changed`, `fingerprint_changed`, `linked`, `explored`, `department_mentioned`, `person_mentioned`, `title_failed`, `follow_up_created`, `archived`, `unarchived` |
| `question.*` | `routed`, `asked`, `proposed`, `assigned`, `answered`, `reused`, `disputed`, `superseded` |
| `decision.*` | `confirmed`, `stated`, `superseded`, `retired` |
| `risk.*` | `assessed` |
| `contract.*` | `waiting`, `built`, `signed`, `superseded`, `conformance`, `rederived`, `overlap_found`, `replaced` |
| `notice.*` | `seen`, `dismissed` |
| `agent.*` | `run_started`, `run_finished`, `schema_invalid`, `retry` (a refused reply, asked for once more), `schema_refused` (the provider can't take the schema, so the prompt alone asks for it) |
| `model.*` | `call_failed`, one per failed try: `timeout`, `rate_limited`, `unavailable`, `bad_request`, `model_auth`, `deadline` or `cancelled` |
| `simulation.*`, `evaluation.*` | `simulation.run`, `interim`, `inherited`, `read_failed` · `evaluation.order_flip` (a pick that changed with the order shown, so it counts as a tie) |
| `sandbox.*` | `run`, `refused` (the code failed the check before it ran) |
| `suggest.*` | `run` |
| `plugin.*` | `call`, `connected`, `health`, `sync`, `read_rows`, `rate_limited`, `token_refreshed`, `reconnect_requested`, `address_refused` |
| `ticket.*` | `ingested`, `held` |
| `index.*`, `kb.*` | `index.stored`, `fetched`, `missing`, `purged` · `kb.reindex_queued`, `purged` |
| `department.*`, `areas.*`, `business_user.*` | `department.created`, `matched`, `match_refused` · `areas.resolve_failed` · `business_user.added`, `changed`, `removed` |
| `ui.*` | `client_error` |
| `queue.*`, `worker.*` | `queue.enqueue_refused`, `heartbeat_failed`, `pending_failed` · `worker.recover` |

An event holds IDs, counts and kinds: `person_mentioned` has how many, never who, and `address_refused` has the reason, never the address.

## 4. Levels

| Level | Use for |
|---|---|
| `DEBUG` | Detail, and what repeats every few seconds, such as a sync that found nothing |
| `INFO` | A change of state, or finished work |
| `WARNING` | Something went wrong and was handled: a retry, a rate limit, a source that couldn't be read |
| `ERROR` | It failed, and someone or a retry has to act |

`IQ_LOG_LEVEL` sets the lowest level written.

## 5. What never goes in

- Passwords, tokens and keys, and anything from a sign-in or connect request, whose address can hold a one-time code.
- Names, email addresses, and the text of requests, tickets, prompts and replies.
- Records, and anything read from a connected system.
- An error's own message: its class or kind is enough.

**No filter catches mistakes.** Nothing hides a secret that code logs by accident, so check it in review. Tests check the most likely places.

Traces follow the same rules. `IQ_TRACE_CONTENT=true` adds prompts and replies to them, and the app refuses to start with it outside development.

## 6. How it works

- **Logs:** `structlog`, behind `core/logging`. `bound()` adds the CR and run to every line in a block.
- **Traces** ([ADR 0020](../adr/0020-tracing.md)): `core/tracing` is the only module that imports OpenTelemetry. The worker sends spans over HTTP to the address in `OTEL_EXPORTER_OTLP_ENDPOINT`, with `OTEL_EXPORTER_OTLP_HEADERS` for a key. With no address, tracing is off. Each job, agent run and model call has a span (14 §7); syncs and API requests don't.
- **On your machine:** two lines in `.env` (see `.env.example`, Traces) and `make up` start Phoenix at `http://localhost:6006`.
- **Errors in the browser** go to `POST /api/client-logs`, which logs them as `ui.client_error`: the error's class, the page, which part of the app caught it, and where it happened in our scripts. Never its message, and never who saw it. Someone must be signed in, and each person can send about 30 a minute.
- **Following one request:** the API takes `X-Request-ID` and `traceparent` if the caller sent them, and passes them to the job it queues. A job's trace ID is also on its log lines and its `agent_run` rows.

## 7. Debugging

**Start from the CR, not from the logs.**
1. Open its **Timeline**. Each step shows its time, reason and outcome. As an admin, open a step's model calls to see what each read and returned.
2. `make logs CR=CR-1042` shows its log lines. It needs `IQ_LOG_FORMAT=json`.
3. With tracing on, open the run's trace for the time, tokens and cost of each call.
4. If an agent behaves differently, compare the version and prompt hash of a good and a bad run.

| What you see | Look at | Usual cause |
|---|---|---|
| A CR doesn't move | Its last event, and `docker compose logs worker` | The worker isn't running, or a model call failed |
| "Provisional" risk with a system named | `plugin.call` and the connection's health | An expired sign-in, or a system that can't be reached |
| A question asked twice | The two questions' keys | Different keys, scopes that don't overlap, or a decision that expired |
| A wrong figure | Simulate: the record, the parameters and the program | A source that wasn't read, or a parameter that was assumed |
| A high cost | `agent_run` by agent | A retry on every run, or a very long input |

| For | Tools |
|---|---|
| **An agent** | `make eval AGENT=logiq SUBSET=5`, and the scripted model in tests |
| **A plugin** | Its health check, and its contract tests on recorded replies |
| **The API** | 13 §9 |
| **The site** | The Next.js overlay, React DevTools, and Playwright's trace of a failed test |

**When you finish,** remove debug code, and drop databases that tests left behind (`make db-clean`). A recorded reply must be invented or scrubbed before it is committed.
