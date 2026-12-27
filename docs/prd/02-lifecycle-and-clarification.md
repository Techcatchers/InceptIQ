# 02 · Lifecycle and clarification

## 1. Principles

- **Events are only ever added.** A status follows from them.
- **Every event records** the time, the actor (a person, or an agent with its version), the reason and the evidence.
- **Only the moves in §2 are accepted.** `core/lifecycle/machine.py` holds them.
- **Waiting is a status,** never an open agent session.
- **A changed decision or kept record resets approvals,** because it changes the CR's fingerprint.

## 2. Statuses

| Status | Entered when | Next |
|---|---|---|
| `received` | A request is typed, or comes from Jira | `understanding` |
| `understanding` | LOGIQ is filling the card | `needs_clarification`, `ready_to_explore` |
| `needs_clarification` | Something blocking is unclear | `awaiting_answers` |
| `awaiting_answers` | Questions were asked | `ready_to_explore`, `needs_clarification` |
| `ready_to_explore` | Every blocking question is settled | `exploring`, `awaiting_answers` |
| `exploring` | LOGIQ is reading the code and planning models | `impact_mapped`, `needs_clarification` |
| `impact_mapped` | What the change touches is known | `risk_assessed` |
| `risk_assessed` | The risk is scored | `in_business_review` |
| `in_business_review` | PROTOLAB simulates, and the owner reviews | `awaiting_approvals`, `needs_clarification` |
| `awaiting_approvals` | The owner approved; departments sign | `approved_for_dev`, `in_business_review` |
| `approved_for_dev` | The contract is closed | `in_development` |

After that, the lifecycle defines `in_development`, `verifying`, `verified`, `released` and `learned`, for work that happens outside InceptIQ. Nothing moves a CR there yet.

**From any status that isn't final:** `on_hold`, `rejected`, `withdrawn`, `superseded` and `reopened` (which goes back to `understanding`). Each needs a reason.

**What moves a CR back or sideways:**
- **A reply from the owner** while questions are open makes LOGIQ read the request again (ADR 0008). Replies sent close together make one run. Anyone else's reply is stored and re-runs nothing.
- **Stop LOGIQ** puts the CR `on_hold`. The owner or an admin can then edit the request, or run it again as written. Editing ends for good once an approval is asked for.
- **A failed or blocked repo doesn't stop a CR.** It raises the risk and is named.
- **Request a change,** on an approved CR, starts a follow-up linked to its contract (ADR 0015).

## 3. Question statuses

A question is `asked`, then `answered` and `confirmed`. Instead of being asked it can be `reused`, from an earlier decision. Three more states come from asking the requester first (ADR 0010): `proposed` (a department is suggested), `stated` (the requester answered a department's question) and `disputed` (two answers conflict). A question an edit made pointless is `superseded`.

## 4. The requirement card

| Slot | Blocks? | Example: "Pay 8% commission on closed deals, net of customer credits, from next quarter" |
|---|---|---|
| `change.from`, `change.to` | yes | 6% of the booked amount → 8% on closed deals, net of credits |
| `applies_to` | yes | "Closed deals": which date decides? Are amended deals included? |
| `effective_from`, `in_flight` | yes | What about deals booked before the quarter and closed after it? |
| `constraints` | yes | Is the quota threshold an accelerator or a cap? |
| `examples` | yes | PROTOLAB's scenarios fill it (ADR 0012) |
| `requested_by`, `why` | no | Sales leadership: pay on realised revenue |
| `exceptions`, `success_measure`, `out_of_scope` | no | |

A change of one value needs fewer slots. Every value carries its source, a label (*observed*, *stated*, *inferred* or *confirmed*) and a confidence.

## 5. Finding what is unclear, and asking

**LOGIQ looks for:**
1. a blocking slot with no value;
2. a term the project's glossary doesn't define;
3. a vague amount, such as "small", "fair" or "some customers";
4. a phrase with more than one meaning;
5. a conflict with a confirmed decision, or with what the connected system does today.

**It looks before it asks.** Whatever the glossary, earlier decisions or the code already answer is taken from there, with its source.

**How it asks:**
- Choices, plus "other", with why it matters.
- At most 5 questions per person per round, the most money at stake first.
- **The requester first.** A question about another department's rule is *proposed*: the requester sends it to them, or answers it themselves. Their own answer is then *stated*, and that department approves it before the contract closes. Tagging a department or a person sends it straight there.
- Only the question's card settles a question. A reply in the conversation adds to the request.
- Two answers that conflict put it in dispute, and the owner decides.

**It refuses to guess.** If it can't tell what kind of change this is, it stops and says what it understood.

**Later stages can ask too.** Exploring may find something unclear in the code. After simulating, PROTOLAB asks about any guess that changes a result, and about two readings it can't choose between, **at most one round per CR** (ADR 0012 §5, §12.8). A guess nobody settles is named in the contract as "assumed, not decided".

## 6. Don't ask twice

**Every question has a key,** such as `comp.commission.credit_basis`, and a scope, such as a team or a deal type. An empty scope means everything. Before a question is asked, code looks for a decision with exactly that key and an overlapping scope:

| Found | What happens |
|---|---|
| A confirmed decision that hasn't expired | **Reused:** shows who decided and when |
| One that expired, was superseded or was retired | Asked again, with its history |
| None, or a scope that doesn't overlap | Asked |

- Decisions belong to the **organization**, so one project's answer is reused in another. What was read from systems belongs to the project.
- Each decision keeps the versions of the sources it was given against. Asking again when a source has changed isn't built.
- A retired decision stays in force on the CRs that already hold it (ADR 0017).
- Signed contracts are looked up the same way, by the code they cover (ADR 0015).

## 7. What a record looks like

```json
{"cr": "CR-1042", "type": "status_changed", "from": "awaiting_answers", "to": "ready_to_explore",
 "at": "2026-11-24T09:41:07Z", "actor": "agent:LOGIQ@0.12.0",
 "reason": "all blocking questions answered", "evidence": ["Q-1042-02", "Q-1042-04"]}
```
