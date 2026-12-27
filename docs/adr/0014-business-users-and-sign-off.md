# 0014 · Business users, departments and sign-off

**Status:** accepted · **PRD:** 01 FR-4, FR-11, FR-13, FR-18; 02 §3, §5; 03 §1–§3; 11 §2–§3; 14 §6 · **Amends** ADR 0002 §2, 0010 and 0012 §8

## Context

Every business is organised differently, so a fixed list of roles in code fits nobody. The business should say which people and departments exist and who may sign for each. INCEPTIQ then works out which department a question belongs to, and who has to approve the result.

## Decision

### 1. People, departments and projects

| Table | What it holds |
|---|---|
| `department` | One list for the whole org |
| `business_user` | A person in a project |
| `business_user_department` | Their departments, each with **signs off** or not |
| `area_department` | Which department a question area belongs to (§2) |

- **Sign-in gives identity and the app role only.** Departments and sign-off come from the business.
- **A person exists as soon as they're added,** by username or email, and can be asked before their first sign-in. Names are compared without case.
- **A project's ID is made from its name** and never changes. Names are unique within the org.
- Old settings for fixed roles in `.env` are still accepted and ignored, so an older file boots; an unknown key still fails.

### 2. Which department a question belongs to

- A question's **area** is the first two parts of its key, which LOGIQ writes in the request's own words. No business domain is built into the code. Fixed areas exist only for code authors and the three risk floors: financial reporting, employee pay, and sensitive attributes.
- **LOGIQ's Matcher** picks the department, on the `fast` alias. It reads the area and the project's department names, and answers one of them, `none` or `ambiguous`. Code checks that the answer is on the list. `none` and `ambiguous` mean the requester.
- **The pick is stored** per project and area until the project's departments change, so it is consistent and costs nothing the second time.
- Its eval set covers synonyms, two equally good departments, none that fits, and a department name that tries to give an instruction.

### 3. Who may answer

- Asking a department means asking its **sign-off people**. Any one of them decides.
- **They can assign** a question to someone else in the department, who then decides for it.
- A person mentioned in the request or a reply gets their department's questions, ahead of its other sign-off people.
- The rest of the department sees the question, but can't answer it.
- The requester can always state an answer (ADR 0010 §3).
- When the people asked have left the department, it goes back to the sign-off people.

### 4. Who signs

**The signers are worked out by code when the contract is built, and frozen with it:**
- every department that was asked, answered for, or mentioned;
- every department that a risk floor brings in, even if nobody asked it anything;
- every person the requester tagged, for themselves.

The rules:
- **One signature per department,** from a sign-off person or someone it assigned a question to. A tagged person signs for themselves even after their department has. One press can count as both.
- A change that adds a signer supersedes the version, with the reason.
- The contract closes when every signer has signed and no stated rule waits.
- **With no department involved and nobody tagged, the requester's approval closes it, and the page says so:** "Approved by the requester alone at High risk: no department was involved". Any risk floor that matched no department is listed under it.
- A signer who leaves the project is shown as no longer needed, never dropped silently.
- **The risk level adds no signer by itself.** Floors do.

### 5. Mentions

A mention is a department or a person picked from the project's list, never read from the text, at most 3 per message, and only the requester's count. A department is asked its waiting questions. A person is assigned their department's questions, and becomes a required signer.

### 6. The API

Departments and business users have their own routes: admins change them, and any signed-in user can read them for the pickers. Questions, decisions, contracts and the People tab name departments and people, never role codes.

### 7. Logs

Events carry IDs and counts, never a name, a username or an email.

## Rejected

| Option | Why not |
|---|---|
| Fixed roles that the business renames | They still don't fit the business |
| Matching areas by keyword or embedding | It misses "Compensation" for pay, and can't say "ambiguous" |
| An admin's table of areas | More setup for every project |
| Everyone in a department decides | Nobody would be accountable |
| Routing open questions again when departments change | It would undo what people chose |
