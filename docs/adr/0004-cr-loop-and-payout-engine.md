# 0004 · The change-request loop and the payout engine

**Status:** accepted · **PRD:** 02, 03 §1–§2, 05 §2, 06 §1–§3, 07 §1–§2 · **Builds on** ADR 0002 and 0003 · **Extended by** ADR 0007 (exploring), 0008 (replies, cancel, edit), 0010 and 0014 (who is asked)

## Context

A change request (CR) has to go from a sentence someone typed to a set of confirmed decisions, with a record of who decided what. That needs a lifecycle that can't be skipped, questions that reach the right person once, a risk level anyone can recompute, and a payout engine for the commission example whose every cent is explained.

`core.lifecycle`, `core.risk` and `core.knowledge` are independent siblings by import contract, so something must sit above them.

## Decision

### 1. Packages

| Package | Holds |
|---|---|
| `core/engine` | The commission payout engine: pure functions |
| `core/lifecycle` | The transition table, status as a fold over events, the fingerprint. Pure. |
| `core/risk` | The rubric (level, floors), routing (who answers) and RACI (People). Pure. |
| `core/knowledge` | The ledger: questions, answers, decisions, and the "don't ask twice" lookup |
| `core/agents/logiq` | LOGIQ's agents: specs, schemas and prompts. No direct ADK import. |
| `core/cr` | The loop, above all of these: each stage, answers, and the read models for the screens |
| `core/redis.py`, `core/queue.py` | The only importers of `redis` and `saq` |
| `core/worker` | The queue worker |

### 2. Tables

Every table has `org_id`; text IDs are prefixed; times are `timestamptz`; money is integer cents.

| Table | What it is for |
|---|---|
| `cr` | The request: its text, change type, owner and cached status; `card_version` and `fingerprint`; `facts` (LOGIQ's cited facts); an `idempotency_key` unique per project |
| `event` | What happened to a CR, with the actor, reason and evidence. **Insert only:** a trigger refuses UPDATE, DELETE and TRUNCATE. |
| `card_slot` | What LOGIQ understood, slot by slot, each with a quote from the request |
| `question` | A question, its options, why it was asked, its area and department, and who it went to |
| `answer` | One person's answer. A changed answer is a new row. |
| `decision` | A confirmed answer that later CRs reuse: key, scope, value, validity, who decided, and the engine rules it carried |
| `risk_assessment` | Each scoring, with its drivers, floors and unmeasured factors |
| `agent_run` | Each model run: agent, version, model, tokens, cost in integer micro-dollars, outcome |
| `example` | A project's worked examples, each with its inputs and the readings it can have |

`decision.cr_id` has no foreign key, because a decision may come from before INCEPTIQ. The bell is a query over open questions, and People is computed when read, so neither has a table.

### 3. Lifecycle

- `machine.py` holds the whole table of PRD 02 §2 as data, side statuses included.
- Each transition is one `event` row and one `cr.status` update in the same transaction. A refused transition raises `TransitionError` (409).
- A blocking answer disputed after `ready_to_explore` moves the CR back to `awaiting_answers`.
- **Fingerprint:** sha256 over the CR's current decisions (key, scope, value) and its project's examples (ID, inputs), sorted. A change bumps `card_version`, resets approvals and re-scores the risk.
- A transition made by code names the stage's agent as its actor.

### 4. How LOGIQ runs: a queue job

- **The queue is saq on Redis,** behind `core/queue.py`. `REDIS_URL` is required by the API and the worker: unset or unreachable fails at boot. There is no in-process fallback.
- **The flow:** creating a CR appends `received`, commits, queues `understand` under the key `understand:<cr>`, and answers 202. A key that is queued or running is refused, so a CR is never read twice at once.
- **Failures are recorded, not hidden.** The job isn't retried by the queue (the model router already retries). A provider error or timeout writes `run_failed`, the CR stays where it is, and the owner gets **Retry**. An invalid reply is retried once with the error added, then the CR moves to `needs_clarification` with a finding.
- **Nothing strands.** Running jobs send a heartbeat, and a sweep ends one whose worker died. The worker's `recover` runs at startup and every 5 minutes and queues again whatever was left.
- **Separate queues** keep long work from blocking a CR: `inceptiq` (this loop), `index` (code syncs), `tickets` and `trial`.
- **Reminders are manual.** A time limit needs business-day arithmetic and someone to escalate to, and neither exists.

**The Clarifier** is one agent with structured output, no tools and no sub-agents. It returns the change type with a confidence, what it understood and what it can't tell, the slots with a quote for each, four yes/no facts each with its quote, and the ambiguities: a question, why it matters, and its options. **It returns no figures:** code computes each option's consequence with the engine afterwards.

### 5. Routing and risk, in code

**Routing** (`routing.py`). Who answers is decided by ADR 0010 and ADR 0014: the requester first, then the department the question's area belongs to. What this decision fixes:
- **Don't ask twice:** an exact key with an overlapping scope reuses a valid decision, shown with who made it and when. An expired or superseded one is asked again, with its history.
- **At most 5 questions per person per round,** most money at stake first, then blocking ones.
- Two people who may decide and differ make the question `disputed`, and the owner settles it.
- When nobody can answer, nobody is substituted: the owner is told what is missing.

**Risk** (`rubric.py`), PRD 03 §2 as written:
- Impact is the highest **measured** factor. Likelihood is the half-up average of the **measured** factors. The level comes from their product, and floors only raise it.
- A factor with no source is left out and named in `unmeasured`. It is never given a default, and it keeps the level provisional.
- Floors: the change type; employee pay at least Medium; financial reporting at least High; a sensitive attribute in a targeted segment. A system that couldn't be read raises the level one step.

**People** (`raci.py`): Accountable is the owner; Consulted are those the questions went to; the approvers follow PRD 03 §3; everyone else is "not involved", with the reason.

### 6. The engine

```python
def compute(scenario: Scenario, rules: Rules) -> Payout
```

`Scenario` is a deal, the policies and the rep's quarter. `Rules` says how to read the request: the policy by booking or close date; the original or the amended amount; which credits count; and a threshold (none, accelerator or cap). `Payout` carries the result, every step, and any flags. All models are frozen and refuse negatives.

1. **Policy:** the latest one in effect on the booking or close date. None raises `NoPolicyError`, never a default rate.
2. **Amount:** at close, or as amended.
3. **Basis:** the amount less the credits the rule counts. Below zero becomes 0 with a flag.
4. **Commission:** `half_up(basis × rate_bp, 10_000)`.
5. **Threshold:** an accelerator pays more on the part above quota; a cap pays nothing on it.
6. **Flags,** such as an amendment after close.

Integers only: no float and no `Decimal`. **Readings are data, not code:** a reading is an example, a title and its `Rules`. For CR-1042:

| Reading | Example | Policy by | Amount | Credits | Payout |
|---|---|---|---|---|---|
| A | DL-4471 | close | original | none | $24,000 |
| B | DL-4471 | close | amended | none | $18,000 |
| C | DL-4502 | close | original | applied and tagged | $20,000 |
| D | DL-4471 | booking | original | none | $18,000 |
| Approved | DL-4471 | close | amended | applied and tagged, 1.5× above quota | $18,000, flagged |

Property tests compare each step with a `Decimal` oracle, and golden tests hold this table to the cent. The engine covers the commission example and serves as the oracle for PROTOLAB's evals. Any other rule is computed by the programs PROTOLAB writes (ADR 0012).

### 7. The API

`core/api` serves one read model per tab (For you, Conversation, People, Risk, Timeline), the inbox, questions and answers, and the project's examples. The generated OpenAPI file is the contract, and the web's types come from it (`make gen-api`).
- Creating a CR takes an `Idempotency-Key`.
- Only a person the question went to may answer it (403 otherwise).
- `POST …/simulations` is stateless: a changed threshold is another call.
- Approving a behaviour is the owner's act, pinned to the fingerprint, and is refused (409) while any decision has no price.
- Errors are RFC 9457. The web polls the CR every 2 s while a run is going.

### 8. Sample data and the Clarifier's eval set

- `synthetic/cr1042.py` writes the example data with a fixed seed and byte-identical output. `make seed` loads it; it never runs at boot.
- `evals/logiq/clarifier.evalset.json` started from 12 cases: CR-1042, four with one planted gap each, a vague quantity, three complete requests, an unknown change type and two adversarial ones. All its metrics are code: gaps found, false alarms, a valid schema, refusing the unknown, and no figure from the model.

### 10. Small choices the code cites by row

| Row | Choice |
|---|---|
| 1 | Reminders are sent by hand, not scheduled |
| 2 | The web polls; nothing is streamed |
| 3 | A tab with no source yet says "Not readable yet", with no invented content |
| 4 | With no code system connected, the code factors are unmeasured, not failed, so the level isn't raised |
| 10 | `event` refuses UPDATE and DELETE in the database, not only in code |
| 12 | The Clarifier and the Explorer share the `workhorse` alias, so there is one baseline |
| 13 | A CR can be attached to a synced ticket and keep the text as typed (ADR 0011 §5) |

## Rejected

| Option | Why not |
|---|---|
| An in-process task instead of a queue | It is lost with the process, and would be replaced by a queue anyway |
| A job table polled in Postgres | A hand-written queue |
| LOGIQ as a bare model call | It leaves the agent runtime and its eval harness |
| The engine as a tool the model calls | Code calls it after the model returns, so the model never handles a figure |
| `deal` and `credit_memo` tables | They would copy systems of record |
