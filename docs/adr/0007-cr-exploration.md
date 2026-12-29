# 0007 · Exploring a change: sync, find it, read it, map its impact, score it again

**Status:** accepted · **PRD:** 01 FR-7, FR-10; 02 §2; 03 §2; 05 §2; 06 §2; 11 §3; 14 §1, §6, §8 · **Builds on** ADR 0004 and 0005 · **Extended by** ADR 0016 (the Linker)

## Context

Once the request is understood, InceptIQ has to look at the systems it's connected to: is the code up to date, where does the change land, what does it touch, and does what the code does today match what the request says it does? The answer changes the risk level, and may raise new questions.

`core.integrations` can't import `core.cr`, and a queue key that is running is refused, so a job can't queue itself again.

## Decision

### 1. Statuses

- The stage drives `ready_to_explore → exploring → impact_mapped → risk_assessed → in_business_review`. The last three are written together, so the timeline shows each.
- `exploring → needs_clarification` when the code raises a blocking question.
- **The CR rests at `in_business_review`,** where examples and decisions are open. Approving the behaviour doesn't move the status.
- A blocking dispute while exploring or in review goes back to the question, and the CR explores again once it is settled.

### 2. One `explore` job that waits for the syncs

1. **Start:** move to `exploring`, store an `exploration` row, and queue a sync of every repo in scope.
2. **Wait** with a short read every 2 s until none is queued or running. No transaction is held. A repo still busy at the limit counts as failed.
3. **Link and map:** the Linker (ADR 0016), then `what_it_touches` for each repo. The result is stored at once, so it shows whatever happens next.
4. **Read:** LOGIQ's Explorer (§3).
5. **Finish,** in one transaction: the notes, the questions, the new risk score, then the transitions.

| A repo is | When | Effect |
|---|---|---|
| Done | Synced, or unchanged | Explored at that commit |
| Failed | The sync failed or didn't finish | Not explored; the risk level goes up one step |
| Blocked on access | The connection is off or needs reconnecting | As failed, with "reconnect" as the action |

- **A failed repo never stops the CR.** It goes on with what was readable, and "Explore again" runs the stage after a reconnect.
- **With no code connection** the stage says so and moves on; the code factors stay unmeasured.
- **If the job itself fails,** the CR stays in `exploring` with Retry.

A waiting CR holds one of the worker's slots, so several long first syncs can hold up new requests.

### 3. The Explorer: one model run that reads the chosen functions

Code finds and ranks. The model reads the result and says what it means for this CR. It computes nothing.

- **Input,** each part marked as data with its source: the request, the card (what was understood and decided, and the questions so far), the chosen functions with line numbers, and the linked planning formulas. At most 12 functions of 100 lines and 1,200 lines in all. What was dropped is counted.
- **Output:** a note per function (likely to change, unlikely or unclear, why, and the lines it rests on), and at most three questions the code raises.
- **The code is read before anyone is asked.** The Clarifier's questions are held, and the Explorer says of each whether the code already settles it, citing the lines. A settled one isn't asked, and the Conversation says why. Without a verdict that cites a line that was sent, the question is asked. A request too unclear to explore is asked about at once.
- **It checks the request's premise.** When a claim about today contradicts the code or a formula, the requester is asked once (key `request.premise`).
- **Checked in code before anything is stored:** every reference was sent, every cited line is inside it, and no figure appears that the request, the card or the code doesn't write.
- **New questions take the usual path:** reuse, routing, and options priced by code.
- **A reading is reused** while the commits are the same and nothing was decided since. An answer means the code is read again.
- **An invalid reply** is retried once, then recorded as "LOGIQ couldn't read the code", and the CR goes on with the map alone.
- **Eval set:** `evals/logiq/explorer.evalset.json`, on two small sample repos indexed by the real code. It has planted conflicts, code that agrees, questions already settled and adversarial comments, and every metric is code.

### 4. What is stored, and how risk reads it

**`exploration`** has one row per run: each system with its state and commit, the impact map **without source text**, and LOGIQ's notes. A new run keeps the earlier rows.

**The impact set** is the files holding a chosen function. Only it feeds risk, owners and author questions.

| Risk factor | From, over the impact set | Bounds for scores 1–4 (above: 5) |
|---|---|---|
| Systems touched | Connections with at least one file | 1, 2, 4, 6 |
| Complexity | The higher score of commits in a year and call sites | 2, 5, 12, 24 · 2, 5, 10, 25 |
| Test gap | Share of files no test touches, in percent | 0, 25, 50, 75 |
| Defect history | Fix commits in a year | 0, 2, 5, 10 |
| Coordination | Owning teams | 1, 2, 3, 4 |

The bounds are defaults that an org can change in its settings; they aren't calibrated. Money and people have no source, so a level stays provisional. People lists the owners as Responsible.

### 5. The question about a code author

For each unknown author in the impact set, code asks once whether they belong to the org (ADR 0005 §6). The options are the project's people, "accountable but not a member", and "neither"; free text is refused. The answer updates the author, not the behaviour: a `code.` question is left out of the fingerprint, so it never resets an approval.

### 6. The API and the screen

- `GET /api/crs/{id}/impact` serves the map: each system's state and commit, files and functions with the reason they were chosen, LOGIQ's note and cited lines, what they touch, and the data models. **It never includes source text;** a line links to the code host.
- The tab says when it is out of date: a repo has moved since it was read.
- Retry also runs when the last exploration failed, a system was unreadable, or the map is out of date. Outside `exploring` it stores a new map and score and doesn't move the CR.

## Rejected

| Option | Why not |
|---|---|
| The job queues itself again while waiting | Its key is still running, and a key per try would allow two at once |
| The sync job starts the exploration | The lower layer would have to know a job in the higher one |
| Only the 5-minute recovery run | Minutes instead of seconds; it stays as the safety net |

## Consequences

- Up to 1,200 lines of source per CR go to the model provider. They never reach Postgres or the browser.
- **Structured output:** the prompt carries the schema for every model, and the runtime checks every reply, with one retry. A provider listed under `native_schema` in `config/models*.yaml` is also asked to hold a reply to it, when the schema names every key. One that refuses is asked again on the prompt alone.
