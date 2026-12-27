# How INCEPTIQ works, and why

Start here if you want to understand the design or change the code. The [README](../README.md) says what INCEPTIQ is for and how to run it. This page follows one request through, with the reason behind each step.

![Eight steps, from asking for a change to learning from the decisions](images/how-it-works.svg)

## One request, start to finish

> "Pay 8% commission on closed deals, net of customer credits, from next quarter."

**1. LOGIQ reads the request.** It fills in a card: what changes, for whom, from when. "Closed deals" could mean the booking date or the closing date, so that slot stays open. A model does this part, and code checks its answer.
*Why:* two people can read that sentence and pay the same deal $24,000 or $18,000. Better to find out now than on payday.

**2. It looks before it asks.** Code searches the project's glossary, earlier decisions, source code and planning models. Only what they can't answer becomes a question, with choices, for the department that owns the rule. An answer is kept as a decision, with who gave it and when, and the next request reuses it.
*Why:* people stop answering a tool that asks what it could have looked up, or asks twice.

**3. It shows what the change touches,** down to the function and the formula, and scores the risk. The score is code, not a model's opinion: how many systems, how critical, how well tested, how much is still open.
*Why:* the same evidence should always give the same level, and anyone should be able to see how it was reached.

**4. PROTOLAB simulates it.** Two models from different vendors each write a program for the rule as it works today and as it would work after. A sandbox runs both on every case. A third model scores them without knowing which is which, and code picks one, or asks you if it's close.
*Why:* a model can't be trusted to do sums, or to mark its own work. Code can be run, repeated and compared. **So no figure you see was written by a model.**

**5. The owner approves the behaviour, and PACTIQ writes the contract.** It holds the scenarios with their results, the decisions, and a check for each system. Every department involved signs. If a decision changes, the contract's fingerprint changes, and it's signed again.
*Why:* people should sign what the change will do, not a description of it.

**6. Developers build it, and the checks run on what they built.** The contract's checks read the new code or model and compare its results with what was signed. INCEPTIQ suggests a patch or a formula, and never applies it.
*Why:* it only ever reads from your systems, so connecting one is a small decision.

**7. The next request starts from here.** A new change is compared with the contracts already signed. If it would alter a result someone signed for, they're told, and sign again.

## The parts

| Part | What it does | Where |
|---|---|---|
| **API** | Answers the site, checks who you are, and queues work. It never runs an agent itself. | `core/api` |
| **Worker** | Runs the agents and the syncs, from a queue | `core/worker`, `core/cr` |
| **Ledger** | Postgres: requests, events, decisions, simulations and contracts. The one source of truth. | `core/db` |
| **Graph and code index** | What was read from your systems. It can always be rebuilt. | `core/knowledge`, `core/index_store` |
| **Agents** | Single model calls with a fixed shape of reply. No tools, no memory. | `core/agents` |
| **Sandbox** | Runs the programs models write, with no network | `sandbox` |
| **Connectors** | One package per system, which depends only on a small SDK | `plugins` |
| **Site** | A static Next.js site that talks only to the API | `web` |

## Five ideas that explain most of the code

1. **Models draft, code decides.** Statuses, routing, risk, figures, picks and approvals are all code. Models read, draft and ask.
2. **Everything has a source.** A claim cites a line, a formula, a decision or the request. If it can't, it's shown as a guess.
3. **Nothing fails quietly.** Bad settings stop the app at boot. A system that couldn't be read is named, and raises the risk.
4. **Every library sits behind one module,** so changing the queue or the model provider means changing one file. Tests on the imports enforce it.
5. **The core doesn't know any vendor.** What is particular to Jira or Anaplan lives in its connector, so a new one doesn't touch the core.

## Where to go next

| You want to | Read |
|---|---|
| Know what it must do, and what isn't built yet | [Product requirements](prd/01-product-requirements.md) |
| Understand the architecture | [Architecture](prd/06-architecture.md), and the [decisions](adr/README.md) behind it |
| Add a connector | [Integrations](prd/04-integrations.md), and [ADR 0001](adr/0001-plugin-sdk-and-registry.md) |
| Change an agent | [Agent guidelines](prd/14-agent-engineering-guidelines.md), and [how they're measured](prd/08-evals.md) |
| Change the API or the site | [Backend](prd/13-backend-guidelines.md) and [frontend](prd/12-frontend-guidelines.md) guidelines |
| Send a pull request | [Contributing](../CONTRIBUTING.md) |
