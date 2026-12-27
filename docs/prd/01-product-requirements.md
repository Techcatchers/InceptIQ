# 01 · Product requirements

## 1. The problem

A change to a business rule usually goes wrong in three ways:
- **The request is vague.** Developers build what it says, and the business finds out in testing that it meant something else.
- **The rule is spread out.** Code, databases, planning models and spreadsheets each hold their own version of it, and some of it is only in people's heads.
- **Nobody sees the risk early:** who should be involved, how big the change is, what else it touches.

**An example.** A sales rep expected $24,000 and was paid $18,000. Each team sees a part of the answer:

| Team | Asks | Sees |
|---|---|---|
| Sales rep | "Why am I $6,000 short?" | Their own payout |
| Sales operations | "Was the deal amended after it closed?" | The CRM record |
| Finance | "Was a customer credit applied?" | The ledger |
| Compensation | "Which policy applied?" | The plan's rules |

What is missing is one shared version of the rule that everyone can see working before it goes live. INCEPTIQ is that. Commission is only the example: it works for any rule it can read in code or in a planning formula.

## 2. Principles

1. **Ask before building.** What is unclear is settled with the business before a developer sees the change, and nothing is asked twice.
2. **No model states a figure.** Every number comes from code that ran.
3. **Impact and risk are worked out and explained,** not guessed.
4. **INCEPTIQ never changes the systems it reads.** It suggests changes, and people make them.
5. **Measure it.** The agents have evals with baselines ([08](08-evals.md)).

## 3. Who uses it

| Person | Does |
|---|---|
| The requester, who owns the request | Asks for the change, answers questions, approves the behaviour |
| People in the departments it affects | Answer questions about their rules, and sign the contract |
| Developers and testers | Build from the contract and run its checks |
| Admins | Connect systems, add people and departments, look after the Knowledge base |

## 4. Scope

**Not goals:** making changes in connected systems, and learning across customers.

**Not built yet:**
- replaying past records, to prove that the simulation of today's logic is right (FR-8);
- attaching the contract's checks to the Jira ticket and the pull request;
- watching results after a change goes live;
- writing what was learned back as documents (FR-14);
- time limits with automatic reminders and escalation, and alerts by email or chat;
- tuning the risk levels from what happened after release;
- connectors for HubSpot, Microsoft 365 and Oracle Fusion;
- encrypting connection tokens in the database.

## 5. What it does

### FR-1 · Connect systems ([04](04-integrations.md))
- An admin connects GitHub, Azure DevOps, Jira or Anaplan by signing in, and a database with a read-only account.
- Each connection shows its account, its access, its last sync and its health.
- **AC4.** No token or password appears in a log, a prompt or a response.

### FR-2 · Take in a request
- Someone types it, or it comes from a Jira issue that matches the project's filter.
- A project needs at least one connected system, because LOGIQ reads a request against them.

### FR-3 · Find what is unclear ([02 §5](02-lifecycle-and-clarification.md))
- LOGIQ fills a card. Each slot has a source, or is marked missing or vague.
- It lists vague terms, missing facts, conflicts with earlier decisions, and phrases with more than one meaning.
- If it can't tell what the request is about, it stops and says what it understood. It doesn't explore.

### FR-4 · Ask ([02 §5](02-lifecycle-and-clarification.md))
- Questions have choices, plus "other", and say why they matter.
- They go to the requester first. A department is asked when the requester agrees, or tags it.
- At most 5 per person per round, the most money at stake first.
- Two answers that conflict put the question in dispute, and the owner settles it.

### FR-5 · Don't ask twice ([02 §6](02-lifecycle-and-clarification.md))
- Before asking, code looks for a decision with the same key and an overlapping scope, and reuses it, showing who decided and when.
- A new CR also finds the signed contracts it overlaps (ADR 0015).

### FR-6 · A lifecycle on record ([02 §2](02-lifecycle-and-clarification.md))
- Every step is an event that is never changed: the time, the person or agent, the reason and the evidence.
- A CR's status follows from its events, and only allowed moves are accepted.
- An approved CR changes only through a follow-up.

### FR-7 · Show the impact ([05 §5](05-knowledge-and-graph.md))
- LOGIQ finds the code and planning formulas a request reaches, starting from business words.
- Impact shows what changes behind the scenes, who works on it, and what calls it.
- A system that couldn't be read is named, and the risk stays provisional.

### FR-8 · Replay today's logic
Not built.

### FR-9 · Simulate (ADR 0012)
- Two models each write a program for today's rule and the new one. Both run in a sandbox on the same cases, and a third model scores them without knowing which is which. Code picks, or asks when it is close.
- Records come from a connected database or planning model, are typed by a person, or are generated. Each says which.
- Results show normal, boundary and exception cases, today and after the change.
- **AC4.** Approvals are tied to the CR's fingerprint, so a changed decision or kept record resets them.
- Cases signed in earlier contracts run again, and a changed result is shown.

### FR-10 · Rate the risk ([03 §2](03-stakeholders-risk-approvals.md))
- Code scores it from the text, again after exploring, and again whenever the fingerprint changes. The same evidence always gives the same level.
- The card shows the level, what drives it, the minimums that applied and what couldn't be measured.

### FR-11 · Bring in the right people ([03 §1](03-stakeholders-risk-approvals.md))
- Everyone involved is listed with the reason.

### FR-12 · Tell them
- For you and the bell show what waits for each person. They are in the app only.

### FR-13 · The behaviour contract ([07 §5](07-synthetic-company-and-test-packs.md))
- Built by code when the owner approves: the behaviour, the decisions, the scenarios with expected results, suggested changes, and each system's check.
- Every rule in it has a source or a decision. A guess that is left is named as one.
- Run checks reads the systems again and says what now matches.

### FR-14 · Write back what was learned
Not built as documents. Decisions and signed contracts are remembered and reused.

### FR-15 · Stay fresh ([05 §6](05-knowledge-and-graph.md))
- Code and planning models are read again for each CR, if they changed. Jira is read every 30 seconds.

### FR-16 · Evidence
- Every figure opens to how it was worked out, and every rule to its source.

### FR-17 · Eval results
- An eval run writes one row per metric, and can upload them to BigQuery.

### FR-18 · Home ([11 §2](11-ui-and-screens.md))
- One box: "What should we change in *project*?", with suggestions that come from the project itself.

### FR-19 · Projects
- An organization has projects, each with its own connections, people and glossary. Decisions belong to the organization.

### FR-20 · Plugins ([04 §2](04-integrations.md))
- A connector is a separate package that depends only on the SDK. The core never imports one.

### FR-21 · Sign-in ([06 §5](06-architecture.md))
- Users from the settings, or your own sign-in service.

### FR-22 · The Knowledge base (ADR 0017)
- Admins see what is stored and how healthy each source is, and can sync, re-index, purge and retire decisions.

## 6. Other requirements

| Area | Requirement |
|---|---|
| Security | Read-only access, the fewest permissions, and access checked before anything is shown |
| Privacy | A database's rows never reach a model. Logs never hold personal data. |
| Repeatable | Payouts, risk and routing are plain code, and a simulation can be replayed |
| Cost | Every run records its tokens and cost, and has a limit |
| Reliability | A step that runs twice has the same effect as once |
| Maintainable | Every library behind one module, files of 400 lines at most, and tests with the code |
| Logging | One format, registered events, and an ID that follows a request ([16](16-logging-and-debugging.md)) |

## 7. Targets

| Target | Value |
|---|---|
| Ambiguities found | ≥ 90% |
| Results that match an expert's | ≥ 90% |
| Rules guessed | 0 |
| Repeated runs that agree | ≥ 95% |

[08](08-evals.md) says which of these are measured today.
