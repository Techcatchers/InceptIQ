# 07 · The sample company and the contract

The sample is an invented company that changes how it pays sales commission. **Commission is the example, not the product:** InceptIQ works on any rule it can read. Everything here is made up, and generated from one seed, so it is the same each time.

## 1. The company

| Part | What there is |
|---|---|
| **The policy** | Until 31 December 2026: 6% of the booked amount. From 1 January 2027: 8% on closed deals, net of customer credits. |
| **A sales database** (`demo-erpdb`) | Customers, sales people, invoices and payments, in tables shaped like ERPNext's, read by an account that can't write (ADR 0013 §12) |
| **Code** | A small commission engine, in `evals/logiq/fixtures/commission_repo` |
| **A planning model** | A compensation plan and a forecast, with three unrelated models beside them, as recorded responses for tests |
| **Tickets** | Text for Jira issues, in `synthetic/jira_tickets.py`. Nothing writes to Jira: you would create them by hand. |
| **What was decided before** | D-0142, "customer credits reduce the commission basis", and a glossary |

> **CR-1042:** "Pay 8% commission on closed deals, net of customer credits, from next quarter."

## 2. One sentence, four readings

**Deal DL-4471** was booked on 18 December 2026, closed on 12 January 2027 at $300,000, and amended on 3 February to $225,000. **Deal DL-4502** was booked and closed in the new quarter at $300,000, and its customer has a $50,000 credit.

| Reading | Basis | Rate | Pays |
|---|---|---|---|
| A. The new policy at close, on the original amount | $300,000 | 8% | **$24,000** |
| B. The amendment changes the basis | $225,000 | 8% | **$18,000** |
| C. The credit reduces the basis (DL-4502) | $250,000 | 8% | **$20,000** |
| D. The old policy, picked by the booking date | $300,000 | 6% | **$18,000** |

B and D pay the same for different reasons. **A right number can hide a wrong rule,** which is why a contract covers several cases, not one.

**What was decided:**

| Decision | Choice |
|---|---|
| Which policy | The one in effect when the deal closes |
| Amendments | They change the basis. One after the payout is flagged. |
| Credits | They reduce the basis (D-0142, reused). One posted after the payout is flagged, and the paid amount stays. |
| Quota | Above 100%, a 1.5× accelerator, not a cap |

## 4. Making the sample

| Command | What it does |
|---|---|
| `make demo` | Adds the sample project: people, decisions, the glossary and the sales database |
| `make seed` | Adds CR-1042's worked examples to a project, for the older commission screens and the evals |
| `make dbs` | Starts the sales database |
| `docker compose down -v` | Deletes all local data |

`synthetic/cr1042.py` and `synthetic/erp_db.py` write the data. Both use only the standard library, and always give the same output.

`make demo` leaves the worked examples out on purpose. In a project that has them, Simulate shows the commission engine's figures instead of simulating the request.

## 5. The behaviour contract

PACTIQ builds it, in code, when the owner approves a simulation (ADR 0012).

| Part | What it holds |
|---|---|
| **The behaviour** | One plain statement, and each scenario with its expected result |
| **The decisions and parameters** | Who decided what, when, and the source of every value. A guess that nobody settled says "assumed, not decided". |
| **Suggested changes** | For each system that owns the rule: a code patch, a formula, or new tables. Never applied. |
| **The checks** | For each system and scenario: does today's logic give the agreed result? |
| **The signatures** | Who signed, for which department, tied to the fingerprint |

**Before the change is built,** the checks fail on the scenarios that are meant to change. That is the developers' list of work. **After,** Run checks reads the system again, and they should pass. Scenarios that were meant to stay the same are checked in the same run.
