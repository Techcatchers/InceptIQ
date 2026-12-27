# 0008 · Replies, stop and edit, the expense card, and a credit after a payout

**Status:** accepted · **PRD:** 01 FR-3, FR-9; 02 §2, §5, §6; 03 §1; 07 §2; 14 §6 · **Builds on** ADR 0004 and 0007

## Context

A request is rarely complete the first time. Its owner needs to add to it, stop LOGIQ, or reword it, without losing the record of what was said and decided. Finance needs to see what a change does to expense. And the engine needs a rule for a credit that arrives after a commission was paid.

## Decision

### 1. LOGIQ reads the request again when its owner replies

**The request is the owner's words; decisions are the answers of those who may decide.** So only the owner's replies join LOGIQ's input, and a reply never answers a question: only the question's card does.

- **When:** the author is the owner and the CR is in `needs_clarification` or `awaiting_answers`. Anyone else's reply, or one at another time, is stored and shown.
- **How:** the CR moves to `reopened`, then `understanding`, and the same `understand` job runs with the same failure paths.
- **One run per burst:** the job waits 5 s, then reads every reply so far. A reply that arrives while it runs is read in another pass, at most three per job.
- **Input:** the request, the owner's last 10 replies (8,000 characters in all) and the questions already asked, each marked as data.
- **Ask once holds in code:** a question whose key the CR already has is dropped. A re-read never closes, rewords or repeats one.
- **At most 10 re-reads,** counted from the last edit. Past that, the reply is stored and a finding says so.

### 2. The commission-expense card

`GET /api/crs/{id}/expense` compares today's rules with the CR's behaviour on the project's normal examples. The engine computes each line and the sums, in integer cents. "Today" is the reading the project marks as its forecast, and with none there is no card. If any line can't be computed, there is no total.

### 3. A credit posted after the payout

`Scenario.paid_on` and `Credit.posted_on` are optional dates. A counted credit posted after the payout is **late**: the payout stands, and the difference is reported as `variance_cents` with the flag `credit_after_payout`. Nothing is clawed back. With a payout date set, a counted credit with no posting date is an error, never a guess.

### 4. What the Impact tab also says

- Each repo's sync time, and which repos moved since they were read.
- **Decision tags on a file:** only from questions the code itself raised there. A file with none has no tag; it is never guessed.
- Why a reading failed, as a code. The web owns the words.
- Where an author appears in the code, for the question about them. No line numbers: the index keeps commits per file, not line by line.

### 6. Stop, edit and run again

**Stop LOGIQ** (the owner or an admin) ends the work in flight. In one transaction it closes the open run, records who did it, and moves the CR to `on_hold`. Then it aborts the job. A job that finishes first wins, and one that wakes after the stop writes nothing. Nothing restarts by itself.

**Edit request** changes the text and runs LOGIQ again:
- **When:** after a stop or a failed run, or while the CR waits on clarification and LOGIQ is idle.
- **The edit lock:** once an approval has been requested, the text can't change. Raise a new request instead.
- **The ledger keeps both texts.** Earlier replies were about the old wording, so they are no longer read.
- **Unanswered questions from the old wording are superseded.** Answered ones stand with their decisions, and a disputed one stays for the owner.

**Run again as written** runs a stopped CR with the same text.

The full request and a timer for the running stage are shown on every tab.

## Rejected

| Option | Why not |
|---|---|
| Any participant's reply is read | Someone asked a question could change what the request means |
| New transitions instead of `reopened` | The same effect, with a bigger table to prove |
| A queue key per reply | Two runs of one CR at once |
| Moving a stopped CR to `needs_clarification` | It would say LOGIQ found a gap when it found none |
| Expense as part of the simulation's reply | That call is stateless and doesn't know the CR's decisions |

## Consequences

- The fingerprint doesn't include the text, so an edit alone doesn't move it. New decisions do.
- A reply after exploring starts is stored and visibly not read.
