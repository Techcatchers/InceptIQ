# 0018 · The code index on object storage, with no clone kept

**Status:** accepted · **PRD:** 01 FR-7, FR-15; 05 §6; 06 §1, §4, §6; 13 §3, §5; 15 §8; 16 §3 · **Builds on** ADR 0005 (the code index), 0007, 0012, 0016 and 0017 (Purge)

## Context

Each repo's text index (`text.db`, a SQLite file) used to live on the worker's disk beside a clone of the repo. A second worker couldn't read it, a restart in the cloud lost it, and a server kept a full copy of someone's source between syncs. It also held only the newest commit, so a simulation could read newer code than the exploration it was based on.

## Decision

### 1. `core/blobs.py`: the only way to object storage

- Put, get, exists and delete by prefix, on Google Cloud Storage. Locally, the same code talks to the `fake-gcs` container, so local tests exercise the real path. The emulator is refused outside development, unless the one-server install asks for it (`IQ_INDEX_BUNDLED_STORE`).
- **An object is never overwritten.** Storing the same one again counts as success.
- A download lands whole or not at all, with its checksum checked. Every call has a time limit.
- **Errors carry a kind and fixed text,** never an object's name, the bucket or the library's message.

### 2. One object per repo, commit and indexer

```
<org>/<project>/<connection>/<owner>__<name>/<commit>/<indexer>/text.db
```

The indexer's version is in the key, so a rebuild with a new indexer is a new object and a cached copy is always right. `core/index_store.py` is the only module that knows this layout. The worker's cache uses the same path without the org.

### 3. A sync stores before it loads

Clone, index, build `text.db`, **store it**, read the history, then load the graph. So the graph never moves to a commit whose text isn't stored. If storing fails, the sync fails, says so, and leaves nothing in the cache. An unchanged commit that is already stored skips all of it. Re-index at the same commit keeps the stored text and reloads the graph.

### 4. Readers ask for the commit they mean

- `fetch` returns a cached copy, or downloads one within 120 s. The cache keeps the 3 most recent commits of a repo, and never drops a copy used in the last 10 minutes.
- **A missing index is a stated failure, never a skipped repo.** Explore marks that repo as failed. Simulate says the code for that commit is gone and offers Explore again. A second look at a signed contract stores nothing.

### 5. Settings, checked at boot

A worker with a code plugin needs `IQ_INDEX_BUCKET` and `IQ_INDEX_CACHE_DIR`, and stops at boot if the bucket can't be reached or the cache overlaps the temporary folder. The API needs neither. In Google Cloud the bucket is private, deletes objects after 30 days, and keeps no old versions, so a purge really removes the source. An expired commit is rebuilt by the next sync.

### 7. Logs

`index.stored`, `index.fetched`, `index.missing` and `index.purged`, with sizes and counts. Never a name, a path or any text.

### 9. Tests

Integration tests run against the same storage emulator, each with its own bucket (`core/tests/storage.py`).

## No clone is kept

### P.3 A temporary folder for each sync

- **A fresh clone without file history (`--filter=blob:none`)**, in a private temporary folder that is removed on success, failure and cancellation, before the graph is loaded. A sweep removes any folder left by a killed worker after an hour.
- It has every commit, so the change history used for risk is complete. A shallow clone is faster, but counts every old file as changed.
- Only a changed commit costs a clone.

### P.4 Who runs the sync

`IQ_INDEX_RUNNER=local` runs it inside the worker. Outside development it has to be set, so a deployment chooses knowingly that source passes through its worker. `job`, a separate job per sync, isn't built and is refused at boot.

### P.5 The organization comes first in the key

So one organization's source can be listed, protected and purged on its own.

### P.6 Encryption

In Google Cloud the bucket uses a customer-managed key, one per deployment, set in Terraform before the first object is written. A key ring can't be deleted, so a rebuilt deployment imports it.

### P.7 The cache is short-lived

A copy not used for 30 minutes is deleted, by the same sweep that runs every 5 minutes. After a purge, another worker's copy lasts at most that long.

### P.8 What is swept

The sweep covers cached repos that no longer belong to a connection, idle copies, and leftover temporary folders. There is no workspace folder: `IQ_WORKSPACE_DIR` is gone and ignored if set.

### P.10 What the tests hold

Nothing is left on disk after a success, a failure at any step, or a cancellation; a second sync needs no earlier clone; the history facts match a full clone's; an object belongs to its organization; and the sweeps delete only what is theirs.

## Rejected

| Option | Why not |
|---|---|
| Keep the index on the worker's disk | One worker only, and lost on a restart |
| A shared network disk, or the bucket mounted as one | SQLite's locks and small reads don't suit either |
| Postgres full-text search | Source would sit in the main database and its backups, and the ranking differs |
| One object per repo, overwritten | A reader at an older commit would get the wrong code |
| Keep a git bundle in the bucket | It saves seconds, and stores every author's name and email |

## Consequences

- Any number of workers can read the same index.
- Between syncs a worker holds no clone, only recently read indexes.
- A changed commit clones the history again, which takes longer on a large repo.
- A new indexer version, or 30 days, makes older commits unreadable, and the CR says to explore again.
