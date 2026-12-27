# 0015 · Signed contracts are remembered: follow-ups, overlaps, and their cases run again

**Status:** accepted · **PRD:** 01 FR-5, FR-6, FR-9, FR-13, FR-16; 02 §1, §2, §6; 03 §3; 05 §1, §2, §5; 11 §3, §5 · **Builds on** ADR 0004, 0007, 0008 §6, 0010, 0012 and 0014 · **Depends on** ADR 0016 for finding the right code

## Context

Decisions were already reused from one request to the next, but a signed contract was never read again. So a new request on the same function couldn't say what an earlier one had settled there, or whether it breaks it, and two contracts could promise different results for one system. An approved request also couldn't be changed at all.

**Words used here.** A contract version is **closed** once it is approved for development, with or without signatures. Everything below is about closed versions.

## Decision

### 1. Where editing ends and a follow-up begins

| The CR is | It changes by |
|---|---|
| Waiting for an answer, before any approval | Editing it (ADR 0008 §6) |
| Being read by LOGIQ | Stopping, then editing |
| Approved by its owner, or in sign-off | No text change. Answers, kept records and Run again still work, and may supersede the version. |
| Approved for development | **Request a change,** which starts a follow-up |
| Replaced | A link to the newer CR |

### 2. A follow-up is a new CR, linked to the old one

- **A closed contract is never reopened.** Its signatures are for one version, and changing the text under them would leave approvals on something nobody saw.
- "Request a change" opens the box with the old request's text and its mentions, for the person to edit. People and departments that have left are dropped.
- A CR has **one open follow-up at a time.** An archived one still counts until it is withdrawn or rejected.
- `cr.follows_id` and `cr.follows_version` record what it changes. Both CRs show a banner.
- Anyone who can create a request can start one. Access roles never decide who is asked or who signs.

### 3. Which contracts a CR overlaps

- **Exact references, in code.** `core/cr/coverage.py` compares the functions, line items and tables a CR touches with those each closed contract covers, in the same project.
- A follow-up always inherits its parent's systems, from the newest contract in force on each.
- Only systems the new CR changes are inherited. One it only reads gets a note.
- **Overlaps are a snapshot,** taken when the CR is explored and again at each full simulation. So a contract that closes elsewhere never moves this CR's fingerprint or undoes a signature.
- **A stale snapshot stops approval and closing.** If an overlapping contract closed after the simulation, the page says so and offers Run again. Nothing ever closes on an old snapshot.

### 4. Signed scenarios run again

- Each signed scenario of an overlapping contract joins the simulation with its record and its signed result, at most 20 in all. Code adds them, named `I-01` and on. **No model sees their records.**
- **The frame keeps the signed terms** (check 10 in ADR 0012 §3): the same field, output and parameter names, and the decided values, unless this CR's own words or decisions change one. The frame is sent the earlier contract's shape and parameters, marked as data.
- **Code compares each result with the signed one:**
  - **Same:** the change keeps what was signed.
  - **Changed,** with the parameters or decisions of this CR that explain it.
  - **Changed, and not explained by this request:** shown as a possible regression. It doesn't block, because a rule can change without a parameter.
- A case that no longer fits the record's shape is left out by name, with the reason.

### 5. The follow-up's contract, and who signs

- `contract.inherits` records each inherited case, its result and what was left out. The new contract is then the complete signed behaviour for that system.
- **The earlier signers sign again only if something they signed changes.** If nothing does, they are told instead.
- A parent approved by its requester alone brings nobody in.

### 6. Replacing an earlier contract

- **Per contract version and system.** When the new contract closes, it replaces each one it inherited, on that system. Contracts on different parts of one repo stay in force side by side.
- It is stored once, on the new contract, and looked up from there. The old version stays as it was signed.
- A parent whose systems are all replaced moves to `superseded`. One partly replaced keeps its status.
- **Checks never compare one system with two contracts:** a replaced system's cells say which contract replaced them.

### 7. Data

- `cr.follows_id` and `follows_version`, `exploration.baselines`, `simulation.baselines` and `contract.inherits`.
- The links between CRs are checked at commit, so deleting an org works, while deleting only a parent is refused.
- There is no table for overlaps or replacements: both are read from what is stored.

### 8. The API

A CR says what it follows, what follows it, whether it can be changed, what replaced it and which overlapping contracts are newer than its simulation. Refusals name the CR to open instead. Closes in one project run one at a time.

### 10. Limits

- **A renamed or moved function isn't matched,** so the overlap is missed and both contracts stay in force.
- The lookup is only as good as the functions exploration chose (ADR 0016).
- A stale snapshot costs another full simulation.

### 12. On the screen

The follow-up's banner, a card for the contracts it overlaps, the inherited cases with both figures, and the replaced systems on the old contract's page. An unexplained change is amber, never red.

### 13. Notices

- **When a follow-up starts,** the parent's owner gets a notice. **When it closes,** the parent's owner and signers do, except those who sign the new one.
- A notice is read from a ledger event, not stored. `notice_state` keeps only who has seen or dismissed it.
- Notices don't add to the bell's count, which is for questions. An unseen one shows a dot.
- Access roles never decide who gets one.

## Rejected

| Option | Why not |
|---|---|
| Reopen the approved CR | Its signatures would be on text that changed, and developers would lose their target |
| Search contracts by similarity | Similar isn't the same. A false match would bring in people who have nothing to do with the change. |
| A model maps the old names to the new | Nothing could check it |
| Replace scenario by scenario | One system would be checked against two contracts |
| Earlier signers always sign again | They would sign the same behaviour twice |
| Overlaps inside the fingerprint | Someone else's approval would undo this CR's signatures |
| Block on an unexplained change | Code can't tell an intended change from a mistake |
