# 0005 · The code index: find the change by text, map what it touches with the graph

**Status:** accepted · **PRD:** 01 FR-7, FR-10, FR-15; 03 §2.2; 05 §2, §5, §6; 06 §1; 08 E4 · **Builds on** ADR 0003 and 0004 · **Replaces** ADR 0002 §7 · **Amended by** ADR 0016 (ranking) and ADR 0018 (storage)

## Context

LOGIQ needs two things for a CR: **where the change lands** (ranked files and functions, with their source) and **what that touches** (callers, callees, the containing class).

A comparison on ten ERPNext issue → fix pairs (1.15M lines, tests left out) gave file recall@10 and function recall@20:

| Variant | Files | Functions |
|---|---|---|
| BM25 over file text (the baseline) | 0.65 | – |
| Graph only, the best run | 0.45 | 0.36 |
| Text seeds, then a graph walk, then fusion | 0.65 | 0.30 |
| **`hybrid-fn`: the top 10 files by text, then BM25 over the function bodies inside them** | **0.65** | **0.58** |

- **Text finds the change; the graph doesn't help find it.**
- **Leaving test files out matters most:** with them, `hybrid-fn` falls to 0.35.
- Ten pairs give a direction, not a proof.

## Decision

### 1. Every sync clones into a temporary directory

- `core/workspace.py` is the only module that runs git. A sync makes a fresh blobless clone (`--filter=blob:none`), which keeps the history but fetches file contents for one commit only. The directory is removed on every exit, and a sweep removes what a killed worker left.
- **`owner/name` is validated before it becomes a path,** and `clone_url` must be `https://`.
- **The sign-in header goes to git in environment variables only:** never in a URL, an argument or a config file.
- **The repo is untrusted.** Git runs with an environment built from scratch: no hooks, no submodules, no LFS, no redirects, HTTPS only, and symlinks checked out as text files.

### 2. The index: CodeGraph, loaded into our own tables

- `core/indexer.py` is the only module that runs the indexer, CodeGraph v1.2.0, with telemetry off. Changing the indexer changes only this module.
- **Why CodeGraph:** it leaves 2.5% of references unresolved, against 72% of call sites for tree-sitter's name-only resolver, so its callers and callees are more complete. Tree-sitter is faster and smaller, and finds the change equally well.
- **A repo never supplies its own index:** `.codegraph/` is deleted before and after the run.
- Two tables: `node` (a file or symbol, with its lines, signature and docstring) and `edge` (`calls`, `contains`, `imports`, `implements`; a guessed link is marked `heuristic`). **Function bodies never reach Postgres.**
- A load is one transaction per repo, holding the connection's row lock. IDs survive a sync, stale rows go, and an edge to something not stored is dropped and counted.

### 3. The text search: SQLite FTS5

- `core/codetext.py` builds one `text.db` per repo and commit: a table over file text, one over each function's own lines, and one over data-model JSON. Identifiers are split on `_` and camelCase. Ranking is FTS5's `bm25()`.
- It also keeps each file's text, so a slice is always read from the same commit it was ranked at.
- **What is indexed is a short, explicit list** at the top of the module. Tests are stored but not ranked. Files over 1 MB or holding a NUL byte are skipped and counted.
- Where `text.db` is kept, and how the worker reads it, is ADR 0018.

| Option | Verdict |
|---|---|
| **SQLite FTS5** | **Chosen.** No dependency, real BM25, and 1.15M lines build in about 3 s |
| Postgres `tsvector` | A second copy of customers' source in the database and its backups; its ranking has no IDF |
| BM25 in memory at query time | Seconds per query unless cached, and the cache is this index |

### 4. Retrieval: `core/knowledge/impact.py`

Code computes every rank. The model only reads the result.

1. **Find the change.** The top 10 files by text, then the top 20 functions inside them by their bodies, each with at most 100 lines of source. The top 5 data models are listed beside them and never take a file's place. The Linker's words and areas (ADR 0016) are fused in by reciprocal rank (k = 60), and each answered question may add up to two functions.
2. **Map what it touches.** For each chosen function, its callers, callees and containing class, one hop, tests left out. They are listed with the reason, not ranked into step 1.

Every entry carries `why`: a text hit, a call, or the Linker's area. Source reaches LOGIQ marked as data: a repo's text is never an instruction.

`evals/code_index/run.py` scores this code itself on the dev split: 0.65 files and 0.55 functions, one function fewer than the comparison run, because FTS5's BM25 differs slightly.

### 5. The sync job

- **One job per repo,** keyed `sync:<connection>:<repo>`, on its own `index` queue, so a 30-minute sync never takes a CR's slot.
- **Triggers:** "Sync now", saving the project's scope, and once per CR before exploring.
- **Unchanged means nothing runs:** the same commit and the same indexer version, with the stored index still there.
- **Status** per repo is in `connection.sync`: queued, running, ok, unchanged or failed, with its counts. The commit shown is always what the index holds, so a failure clears it and the next run indexes again.
- **Deletion:** a repo that leaves the scope, or a disconnect, deletes its rows and queues the removal of its stored index. If the scope changed while a sync ran, nothing is stored.

### 6. Facts for the risk rubric

Written at sync as **raw counts, never scores.** Unknown means the key is absent, never 0.

| On | Fact | Absent when |
|---|---|---|
| File | Commits in the last 365 days | There is no history |
| File | Fix commits in that year (`fix`, `hotfix`, `revert`) | Under half of the commits follow the convention |
| File | Owning teams, from CODEOWNERS | No file, or no pattern matches |
| File | The three authors with the most commits | There is no history |
| File | Test files that import or call it. Empty means a coverage gap. | The repo has no tests |
| Function | Call sites | It isn't a function or method |

- **A test file** is one whose path has a `test`, `tests`, `__tests__` or `spec` part, or a name such as `test_*` or `*.spec.*`.
- **Authors may not be InceptIQ users.** `code_author` keeps a display name and a hash of the email, never the email. An author matching a person's identity is a member at once; any other is asked about once: "Is this person part of the org? If not, are they accountable for this codebase?" (key `code.author_membership.<id>`, org-wide, not blocking). Only members and accountable outsiders count as owners.
- `impact_facts` in `core/db/repos/graph.py` is the one read function. `core/cr` passes its result to `core/risk`, which stays pure.

### 7. The image and settings

- The image carries `git` and CodeGraph, pinned by version and SHA-256.
- CodeGraph runs on Node 24 from the official image, not the older copy it bundles, so Dependabot offers its patches. It refuses to start on Node 25 and later.
- `IQ_WORKER_CONCURRENCY` (default 4) is how many jobs run at once. `IQ_INDEX_CONCURRENCY` (default 2) limits the indexers across all workers through Redis, since each needs about 1.2 GB at 1M lines.

### 8. In the cloud

No clone and no source stays on the API or the worker. ADR 0018 puts `text.db` in a bucket, one immutable object per commit, encrypted and expired by a lifecycle rule, and read through a short-lived cache. Running the sync itself in a separate, isolated job is that decision's next phase.

## Rejected

| Option | Why not |
|---|---|
| The graph in the ranking that finds the change | It measured worse on functions (0.30 and 0.36, against 0.58) |
| A full clone | Blobless has the same history for a fraction of the disk |
| Keeping the indexer's own database | 273 MB per repo, and a repo could then supply its own index |
| Postgres for source text | Customers' source would sit in the main database and every backup |

## Consequences

- **We hold customers' source** in the stored index until they disconnect or it expires.
- **We hold a little personal data about people who may not be users:** a display name and an email hash per author.
- Embeddings, links between repos, and a push webhook aren't built.
