# 0020 · Tracing: OpenTelemetry behind a facade, with Phoenix as the local viewer

**Status:** accepted · **PRD:** 06 §1.1, §2 · 13 §1, §3 · 14 §7 · 16 §5, §6

## Context

- A simulation makes several model calls, some at once and some retried. The ledger holds each run's totals, but nothing showed them on one timeline.
- Every job has a trace ID: the caller's W3C `traceparent`, or a new one. Its log lines and `agent_run` rows carry it.
- **ADK traces itself** through OpenTelemetry's global tracer. A failed call's span records the exception with its message, which can quote the prompt or the reply: business rules, source code and records, which never go in logs (PRD 16 §5).

## Decision

1. **`core/tracing` is the only module that imports OpenTelemetry,** which an import contract enforces.
2. **Three kinds of span:** the job, the agent run inside it, and each model call inside that. They open in the agents' jobs, `core.agents.runtime.run` and `core.llm`, so a new agent is traced with no code of its own.
3. **Our tracer is private.** We never set OpenTelemetry's global one, so ADK's spans go nowhere.
4. **No text.** A span holds names, IDs, counts and timings. A failure leaves the error's class, never its message. `IQ_TRACE_CONTENT=true` adds prompts and replies to debug a prompt, and boot refuses it outside `ENVIRONMENT=development`.
5. **One trace ID.** The job's span gives the ID that its log lines and `agent_run` rows carry. With tracing off, the ID is still made.
6. **The backend is configuration.** OpenTelemetry's own variables name any OTLP backend over HTTP. With none set, tracing is off. A bad address or protocol stops the worker at boot.
7. **Attributes follow the GenAI conventions.** The change request is the conversation, so a viewer groups all of its traces. `llm.model_name` is the one extra: Phoenix prices a call by it.
8. **Phoenix is the local viewer,** in the `traces` Compose profile and not in the default stack (its image is 1.4 GB). Sign-in is off, because only the machine itself can open the port, and its requests to outside sites are off too.

## Options rejected

- **ADK's own spans:** the recorded exception above, and any ADK release could add an attribute that leaks.
- **OpenInference's instrumentors:** a second set of spans, with text on by default.
- **Langfuse in the local stack:** seven services. It takes the same traces by address and key.
- **Spans for every queue job:** the ticket sync ticks every 30 seconds and calls no model.

## Consequences

- Spans are sent in batches from their own thread. A backend that's down costs traces, never a job, though the worker can take up to 10 seconds longer to stop.
- Phoenix's cost is its own estimate from list prices. Ours is `iq.cost_usd`, the figure in the ledger.
- Tool calls, syncs, the sandbox and API requests have no spans yet, so a trace starts at the job.
- Phoenix is under the Elastic License 2.0: free to run, but not to offer as a service. We don't ship it; Compose downloads it.
