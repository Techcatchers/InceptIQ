# 08 · Evals

## 1. Principles

- **Right answers first.** No eval runs without labelled cases.
- **A baseline beside each result,** where there is a simpler way to compare with.
- **Score with code.** A model scores only what code can't, such as whether a suggestion is relevant.
- **Held-out cases** are never used to tune a prompt.
- **Report the numbers, good or bad.**

## 2. What is measured

The results are in [LOGIQ's](../../core/agents/logiq/README.md#eval-results) and [PROTOLAB's](../../core/agents/protolab/README.md#eval-results) notes, each with its target.

| Eval | Question | Where |
|---|---|---|
| **E1** | Does LOGIQ find what is unclear, and leave a clear request alone? | `evals/logiq/clarifier` |
| **E4** | Does it find the files and functions that a real fix changed? Ten issues from ERPNext, a large open-source ERP, against text search alone. | `evals/code_index`, `evals/code_link` |
| **E11** | Do simulated figures equal the commission engine's, to the cent? | `evals/protolab` |
| **E12** | Does every rule in a contract have a source or a decision? | Checked by code on every contract |
| **E13** | Do repeated runs agree? | `evals/protolab` |

Smaller sets cover the Explorer, the Matcher, the Titler, the Suggester, the planning search and the evaluator. PROTOLAB's also has cases that try to break out of the sandbox, and text that tries to give it orders.

**Designed, and not built:** E2 (getting facts from simulated people), E3 (nothing asked twice), E5 (impact across several systems), E6 and E7 (risk and involvement against experts' labels), E8 (answers from stored documents), E9 (a complete record of every step) and E10 (cost per change). Unit and integration tests cover parts of E3, E7 and E9.

**The targets of [01 §7](01-product-requirements.md)** are measured on small sets of cases we put together. They say how the agents do on those, not in every business.

## 3. The harness

- `evals/harness.py` runs an eval set through ADK's evaluator, with our own metrics, from pytest.
- **By hand, never in CI:** `make eval AGENT=<name>`. It calls real models, so it needs keys and costs money. `SUBSET=5` runs five cases.
- **Read three runs** before calling a change better or worse. Results move from run to run.
- **Each run writes one line per case and metric** to `evals/out/`: the value, the model, the prompt's hash, the commit, tokens and cost. `evals/upload_results.py` can send them to BigQuery.
- A test never calls a model: it replays recorded replies.

**With simulated users,** ADK's trajectory and exact-match metrics don't work.

## 4. The cases

- They are in `evals/`, beside the code that scores them, and all are invented or from open-source projects.
- A public repository's code is downloaded when an eval runs, and never committed.
- **A held-out set** has a recorded hash, and a test fails if it changes.

## 5. Published work this builds on

- **Ambig-SWE** and **ClarifyGPT**: noticing that a request is unclear, by whether its readings differ.
- **LocAgent** and Loc-Bench: finding where a change lands in a large codebase.
- **Just-in-time defect prediction** (Kamei et al.): the factors in the risk score, such as churn and past fixes.
- **tau-bench**: repeating a case to see how stable an agent is.
