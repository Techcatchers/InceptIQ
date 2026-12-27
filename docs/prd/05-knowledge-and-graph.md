# 05 · Knowledge and graph

## 1. What is stored

| Store | Holds | Used for |
|---|---|---|
| **Ledger** (Postgres) | CRs, events, questions, decisions, risk, simulations, contracts | The truth: exact lookups and history |
| **Graph** (Postgres) | Code functions, planning line items, tables, issues, and the links between them | What a change touches |
| **Code text** (object storage) | One searchable file per repo and commit | Finding code by words (ADR 0018) |

Everything in the graph and the code text can be rebuilt from its source. The ledger can't, so back it up.

## 2. Tables

They are in `core/db`, with Alembic migrations (13 §4). Each has `org_id`, and rows that belong to a project have `project_id`. One deployment has one organization. The models in `core/db/*models.py` have every column; this is what each table is for.

| Table | One row is |
|---|---|
| `org`, `project` | The organization, and a project with its settings and glossary |
| `person` | Someone who signs in or takes part, with their access role and their name in each connected system |
| `department`, `business_user`, `business_user_department` | A department; a person in a project; their departments there, and whether they may sign (ADR 0014) |
| `area_department` | The department LOGIQ's Matcher picked for a kind of question |
| `connection` | One system connected to one project (ADR 0003): its account, tokens or secrets, what it may read, its health and its last sync. `details` is set only for a connection made with a form or a pasted token (ADR 0019). **Tokens and secrets aren't encrypted**, and are never in a response. |
| `db_file` | An uploaded SQLite file |
| `cr` | A change request: its text, status, owner and fingerprint, the ticket it came from, and the contract version it changes (ADR 0015) |
| `event` | Something that happened to a CR. **Insert only.** |
| `card_slot` | One slot of the requirement card, with its source |
| `question`, `answer` | A question, and each answer to it. A changed answer is a new row. |
| `decision` | A confirmed answer, with its key, scope, who and when, and until when. It belongs to the organization. |
| `decision_event` | An admin retiring a decision (ADR 0017). Insert only. |
| `example` | A project's sample case, or a record a person kept for one CR (ADR 0012 §4) |
| `node`, `edge` | One thing in a connected system, and a link between two: calls, contains, imports, implements, reads |
| `chunk` | A planning line item's text and its embedding |
| `code_author` | A commit author, by a hash of their email, and whether they work here |
| `exploration` | One reading of the code for a CR: each repo's commit, the functions chosen and why, LOGIQ's notes and links (ADR 0007, 0016) |
| `risk_assessment` | One score, with what drove it |
| `simulation` | One simulation: the frame, records, both runs, the scores and the picks (ADR 0012 §7). `interim` holds provisional results while the evaluator scores. |
| `contract` | One version of a contract, with its signers and checks (ADR 0012 §7) |
| `suggestion` | A suggested request on Home (ADR 0009) |
| `notice_state` | Whether a person has seen or dismissed a notice (ADR 0015 §13) |
| `agent_run` | One model call by an agent: tokens, cost, time and outcome, never the prompt |

**Code in the graph has no source text:** a function has its name, place, signature and docstring. A planning line item has its formula. A database table has its columns and up to 5 sample rows, which only admins see and no model receives (ADR 0013 §7). A count that is missing means "not measured", never zero.

## 3. Where a statement comes from

Everything read from a system keeps the system, the reference, the version (a commit, or a model's revision) and the time. Statements have a label:

| Label | Means |
|---|---|
| *observed* | Read from a system |
| *stated* | Said by a person |
| *inferred* | Concluded by a model |
| *confirmed* | Accepted by the department that owns it |

## 5. How things are found

| Question | How |
|---|---|
| "Was this already decided?" | An exact lookup of the key, with an overlapping scope |
| "Which contracts does this touch?" | An exact lookup of the code they cover, per system (ADR 0015) |
| "Where does this land in the code?" | Text search (BM25) picks the files, then the functions inside them. LOGIQ's Linker adds words from the code itself, and each answer is searched for too (ADR 0016). Then the graph lists what those functions call and what calls them. |
| "Which planning line items?" | The Linker picks the models. Inside them, text search, the Linker's list and embeddings are combined (ADR 0016 §7). Then the formulas say what reads what. |
| "What does it do today?" | The source itself, for the functions that were chosen |
| "What has InceptIQ stored?" | The Knowledge base, for admins (ADR 0017) |

**Similar isn't the same.** Decisions and contracts are looked up exactly, never by similarity. A model adds words to search with, but never ranks.

## 6. Staying fresh

| Source | Read again |
|---|---|
| GitHub, Azure DevOps | Once per CR, when the scope is saved, and on Sync now. An unchanged commit costs one request. |
| Jira | Every 30 seconds, only what changed |
| Anaplan | Once per CR, when the scope is saved, and on Sync now. An unchanged model costs one request. |
| Databases | The structure when the scope is saved and on Sync now. Rows fresh for each simulation. |

- **Re-index** reads a source again even if it didn't change. **Purge** removes what is out of scope or can no longer be read (ADR 0017).
- **A CR keeps the version it was explored at.** Impact says when a repo has moved on, and offers to explore again.

## 7. Ways this goes wrong, and what prevents it

| Risk | What prevents it |
|---|---|
| An old answer is reused after it stops being true | Decisions can have an end date, and an admin can retire one |
| A colleague's answer is treated as the department's | An answer for another department stays *stated* until that department approves it |
| A model's guess becomes a fact | Labels: a guess is never a decision |
| Someone sees another organization's data | One organization per deployment |
