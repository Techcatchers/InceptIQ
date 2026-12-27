# 0009 · Suggestions on Home come from the project's own systems

**Status:** accepted · **PRD:** 01 FR-7; 05 §2; 11 §2; 14 §1, §4–§6, §8 · **Builds on** ADR 0004 to 0007

## Context

A new user sees an empty box and doesn't know what to ask. Generic examples say nothing about their systems. Home should offer a few changes drawn from what is connected: grounded in real entries, with no invented numbers, and never on page load.

## Decision

### 1. One job per project, after a sync that changed something

- A successful sync calls a hook that the worker sets at boot, so the sync code doesn't know about requests or agents. The hook queues `suggest`, keyed by project.
- The job waits until the project's syncs are done, so several finishing together make one run.
- It skips the model call when nothing moved: the stored set carries the commit or revision of each system it was made from.
- An admin or editor can refresh by hand. Reading Home never starts a run.

### 2. The input: a digest built by code

At most 24,000 characters: planning models, modules and line items (with a formula excerpt), files, and function signatures, ranked by how much depends on them. Each entry has a short handle that the model cites.
- Importance goes as words ("widely used", "often changed"), not counts, so there is no number to quote.
- **Never sent:** cell values, list items, notes, function bodies, authors or commit messages.
- With fewer than 5 entries there is no model call.

### 3. LOGIQ's Suggester

One agent on the `everyday` alias, with no tools. It returns 3 to 5 suggestions, each one sentence with a type (a value, a rule or a new capability), the entries it cites and a short reason. It never proposes a target value: LOGIQ asks for that after the request is sent. The digest is data, and instructions inside it are ignored.

### 4. The grounding check, in code

A suggestion is dropped, with no second model call, when it cites something that wasn't sent or no longer exists, writes a number its cited entries don't contain, or repeats another. The list is checked again when it is read, so a shown suggestion always cites live entries.

### 5. Storage

The `suggestion` table is replaced on each run, except for used rows (the CR links back to its suggestion) and dismissed ones. A dismissed suggestion doesn't come back: a new one with the same type and the same cited entries is dropped.

### 6. The API

`GET …/suggestions` returns the list and its state: `preparing`, `ready` or `failed`. Refresh, dismiss and undo are for admins and editors. **A click fills the box and creates nothing,** because a CR needs someone accountable and starts a paid run.

### 7. The screen

Suggestions sit after the recent requests, labelled as examples drawn from the connected systems, with their type and what they touch. They never look like a request: no ID and no status. With nothing stored, a project without requests shows general examples.

### 8. The eval

`evals/logiq/suggester.evalset.json` has 15 development cases, and 5 more are held out. Code checks grounding, invented figures and an injected instruction. A separate model judges whether each is a plausible request (at least 80% must be) and whether it names a target value (none may). Results are in `core/agents/logiq/README.md`.

### 10. Privacy

Names, formula excerpts, file paths and function signatures go to the model's provider after a sync, before anyone raises a request. Suggestions are stored inside the project only, are deleted with it, and never appear in a log.

## Rejected

| Option | Why not |
|---|---|
| Generate on page load | Paid on every visit, and different each time |
| Templates filled in by code | Grounded and free, but they read as a list of parts, not requests |
| Ask the model again when one is bad | Dropping it is cheaper, and nobody misses it |
