# 0010 · The requester is asked first, and confirms before anyone else is

**Status:** accepted · **PRD:** 01 FR-4, FR-11, FR-13, FR-18; 02 §3, §5; 03 §1, §3; 11 §2–§3 · **Builds on** ADR 0004, 0007 and 0008 · **Amended by** ADR 0014 (departments and sign-off people)

## Context

A question such as "which cash flows do you mean?" can only be answered by the person who asked for the change. Sending it to the department that owns the topic wastes their time and gets a worse answer. But a rule the business relies on can't be settled by the requester alone.

## Decision

### 1. Who is asked: one pure function

LOGIQ labels each ambiguity: `intent` (what the requester wants) or `rule` (how a policy or system works). `routing.plan` does the rest, in code:

| The question | Goes to |
|---|---|
| Is about intent, or its area has no department | The requester, always |
| Is a rule, and the requester signs off for that department | The requester, who decides alone |
| Is a rule, and people from that department were mentioned in the request | Those people |
| Is a rule, and its department was picked at the start | That department's sign-off people |
| Is any other rule | **Proposed** to the requester, naming the department |

- Intent never goes to a department, even when every department was picked.
- The premise question (ADR 0007 §3) is always the requester's.
- A question held back by the limit is routed again from what was stored, never worked out again from its key, so nobody's choice is undone.

### 2. Propose, then confirm

"This needs Finance to decide. Ask them?" offers two ways on:
- **Ask** sends it to the department. The requester can also redirect a question that hasn't been answered, or mention departments and people in a reply (at most 3). Mentions are picked from a list, never read from the text.
- **I'll answer** records a **stated** answer (§3).

The person asked may answer, and so may the requester on any question of their own CR. The requester's answer never starts a dispute: the department decides. A mention with no question waiting still brings the department in, with a card that shows the reply.

### 3. A stated answer counts, but isn't approved yet

- It is in force for this CR, so exploring and simulating go on. It is never reused by another CR.
- The department is asked to approve it once the request is clear. Approving keeps the answer; choosing another replaces it, and approvals reset.
- **No contract is built while a stated rule waits for its department,** and no CR can be approved for development with one.

So a rule never reaches a final contract without the approval of those who own it.

### 4. Departments picked at the start

The box on Home has "Send questions straight to", for departments the requester knows are involved, and @mentions for people. Both skip only the confirm step, only for rules, and are fixed once the CR is created. By default nothing is sent to anyone else.

### 5. The API

`POST /api/questions/{id}/department` asks a department or a person (the owner only). A question can also be `proposed` or `stated`. The CR lists what still waits for approval, and each decision says whose approval it needs.

### 6. Plain words

The screens name the person first, then their department, never an internal role: "Waiting on Priya Shah (Finance) since 17:02 · 2 questions". A stated decision always shows "Stated by Sofia · not yet approved by Finance".

### 7. Events

Asking a department, proposing, stating and approving are all events in the ledger, so the timeline shows who brought whom in.

## Rejected

| Option | Why not |
|---|---|
| Ask the department at once | It is involved while the request is still unclear |
| Propose a department for every question | "Is this a request or a question?" would go to Finance |
| Decide from the question's detector | "Several readings" covers both intent and policy |
| Ask for approval only at sign-off | The contract would be built on an answer nobody confirmed |
