# 0016 · From business language to code: finding what a request changes

**Status:** accepted · **PRD:** 01 FR-7, FR-9, FR-10; 03 §2; 05 §2, §5; 06 §2; 08 E4; 11 §3; 14 §1, §5, §6, §8 · **Builds on** ADR 0005 (the code index), 0006 §6 (planning search), 0007 (exploration), 0012 §3 and 0014

## Context

Requests come from the business, in its own words, and the person asking doesn't know which code is affected. Search by words alone fails when the request and the code share none: "change the traditional retrieval way" found nothing in a small library whose code says `search`, `scraper` and `extract`. Planning models have the opposite problem: one common word, such as "cost" or "value", pulls a request into the wrong model.

## Decision

### 1. The Linker: LOGIQ reads a map and names the areas

One call per CR, on the `fast` alias, with no tools (`core/agents/logiq/linker.py`).

- **What it reads:** the request, LOGIQ's card, the owner's replies, and a **map** of each connected repo that code builds from the index: files, classes, functions and signatures, the first line of each docstring, and the start of the README. No function bodies and no authors. A large repo gets a shorter map, down to its folders.
- **What it returns:** up to 5 areas, each with a label in business words and the map entries it means, and up to 24 search words from the repo's own vocabulary.
- **What code checks:** every entry is in a map that was sent, a label holds no figure and no code, and a search word exists in the index. So it can't invent code.
- After two bad replies, the search uses the request's own words and the CR says so. If the provider fails, the job fails and can be retried.
- **It never asks the requester where something is in the code.**

### 2. Ranking stays in code

The model only adds words to search with. Ranking is text search (BM25) with rank fusion:

- **Files:** a search with the request's words, fused with one from the Linker's areas and words. The top 10.
- **Functions:** the same, inside those files. The top 20.
- **Answers are searched too.** Each decision about the behaviour adds a list of its own, using only words nothing else searched for, and at most 6 functions per repo. This finds a rule that first came up in an answer. Answers given after the code was read count the next time it is read.
- Each hit says why it was chosen: the request's words, or an area.

### 3. Linked, not linked, and what people see

- **Linked** means at least one chosen function that the Explorer didn't rule out. **Not linked** is a state of its own: the CR says what was searched for, and suggests describing what people should see change.
- **An unknown impact never reads as low.** Each repo that was read but not linked raises the risk one step and keeps it provisional.
- Impact shows "What changes behind the scenes", one row per area in business words, with the files and functions under it. Sizes are counts from code; no model estimates effort.

### 4. Stored, reused, and what leaves

- `exploration.link` holds the areas, words, commits and state. It is reused when the commits and the words read are the same.
- **What a model receives:** names, signatures, docstrings, up to 4 KB of README, and planning names and formulas (§7). Never a row, a sample or an author.

### 5. Options weighed

| Option | Verdict |
|---|---|
| **The Linker over a map** | Chosen: one cheap call, no new store, every entry checked |
| Embeddings of every function | Slow to build on a large repo, and sends every body to a provider. It is the next step if this stops being enough. |
| Walking the call graph | It needs a starting point, and scored below text search |
| Asking which code is affected | The person asking can't be expected to know |

### 6. Evals

`evals/code_link/` has requests in outcome words against three repos, with the right files and functions labelled: 15 development cases and 8 held out. It includes requests that aren't in the code, and hostile text. The gates cover file and function recall, how precise the areas are, naming no area when there is none, and never following an injected instruction. `evals/code_index` checks that the ranking doesn't get worse for requests that text search already handled. Recorded replies are replayed in tests, so CI calls no model.

### 7. Planning models

#### P1. The map
`core/knowledge/model_map.py` lists each model's modules and line items, with formats, the start of each formula and the first line of its notes. **Never list items, cells or authors.** Planning has its own size limit, so connecting a model never shrinks a repo's map. It goes in the same Linker call, so one area can cover code and planning.

#### P2. Ranking
The Linker's areas choose the **models**; code then ranks the line items inside them, by fusing text search, the Linker's list and embeddings. A valid reply that names no planning area means no planning model is affected. Without a usable reply, the plain search of ADR 0006 §6 is used.

The Linker may choose a model where embeddings may not, because it reads all the models at once and can answer "none".

#### P3. Storage
`exploration.link` holds planning systems beside repos, and `plan` holds the chosen models and line items in order.

#### P4. Who reads it
- **PROTOLAB** reads the stored choice, so a simulation and Impact agree. A line item that has gone is dropped and counted.
- **The Knowledge base** shows each area an entry was used in.
- **Impact** shows planning models beside code, with what each line item reads and what reads it. Measures that only code has, such as churn, are shown as not measured, never as zero.

#### P5. Evals
`evals/plan_search` has 60 development cases and 31 held out. With the Linker, the right model came first in 0.90 of the held-out cases, against 0.57 without it, and recall in the top 20 rose from 0.67 to 1.00.

## Consequences

- A request in business words reaches the code, or says plainly that it couldn't.
- One more cheap model call per CR.
- A wrong area now means a wrong planning model, which the eval measures.
- The planning eval's models are small, so its recall flatters what a large model would see.
