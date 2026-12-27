# 0017 · The Knowledge base: see what InceptIQ has stored, and maintain it

**Status:** accepted · **PRD:** 01 FR-5, FR-15, FR-16, FR-19; 02 §6; 05 §1, §2, §5, §6; 11 §1, §7; 13 §4, §7; 16 §3 · **Builds on** ADR 0003, 0005, 0006, 0007, 0010, 0012 to 0016

## Context

InceptIQ stores a lot: the index of each repo and planning model, decisions, signed contracts. An admin needs to see it, judge whether each source was read properly, and clean up. It can hold tens of thousands of entries, so it has to be searched and paged on the server.

## Decision

### 1. Who sees it

**Admins only.** Every route refuses anyone else, reads included. This is the only thing the role decides here: it never affects who is asked or who signs. Sources, entries and contracts belong to the current project; decisions belong to the organization.

### 2. Reading

- Project data is under `/api/projects/{id}/kb/…`: sources, entries, one entry with its links, and contracts. Decisions are under `/api/kb/decisions`.
- Lists page by cursor, 50 at a time, with an exact total. A bad cursor or an unknown kind is refused.
- Search matches names, references, paths, signatures and formulas in Postgres. No model is called and nothing leaves the app.
- **An entry shows** where it came from, a link to its lines at that commit, its neighbours one step away, and where it was used: contracts, explorations and Linker areas. Source code isn't shown; the link opens it.

### 3. The health of each source

For each repo, model, ticket project or table:

| Check | Says |
|---|---|
| Last sync | When, which version, how long, and any stored error |
| Counts | Entries by kind |
| Version drift | Entries from more than one version |
| Embeddings (planning) | How many line items have one, and how many are out of date |
| Links | How many calls were matched by name only, or across languages; how many formula references couldn't be resolved |
| Stale entries | Entries that are out of scope, or whose access is gone. A passing failure is never stale. |

A sync is the check against the live source; nothing else probes it.

### 4. Maintenance

| Action | What it does |
|---|---|
| **Sync now** | Reads a source again if it changed |
| **Re-index** | Reads and loads it again even if it didn't. Admins only. |
| **Purge** | Deletes the stale entries, in one transaction. It never changes the scope, and doing it twice is safe. |
| **Retire a decision** | §5 |

**Entries are never edited by hand.** They come from their source, and the next sync would overwrite an edit.

### 5. Retiring a decision

- **A retired decision is never reused by a new question, and stays in force on the CRs that already hold it.** Taking it away from them would undo signatures for a change nobody on them made.
- **Superseding** also names a newer decision with the same key and an overlapping scope. It never creates a decision; only an authority's answer does.
- It needs a reason, and is stored as a `decision_event` with who did it. The page lists the open CRs that keep the old rule.
- Only a confirmed decision can be retired. A disputed one has to be settled first, and a stated answer is never reused anyway.
- A CR that holds a retired decision shows a note. It never blocks. Its owner can ask the question again.

### 7. Data

`decision_event` is insert-only and belongs to the organization, because a decision outlives its CR. Listing scans one project's rows, which is quick at tens of thousands; a text index is the next step at a few hundred thousand.

### 9. On the screen

`/knowledge/`, from the account menu, has four tabs: Sources, Browse, Decisions and Contracts. An entry's neighbours are drawn as a small graph, solid for resolved links and dashed for those matched by name only. The screen says "entry", "source" and "link", never "node" or "edge".

## Rejected

| Option | Why not |
|---|---|
| A graph of everything | Tens of thousands of entries can't be read on one canvas |
| Editing entries | The index would disagree with its source |
| A separate admin app or a database console | A second sign-in, and the connections' secrets within reach |
| Reuse the `superseded` status for a retired decision | Every open CR holding it would lose its version in sign-off |

## Consequences

- An admin can tell why a request missed some code: a failed sync, stale entries, or links matched by name only.
- Names, an issue's fields and a table's sample rows are visible here, to admins. Tokens and secrets never are.
