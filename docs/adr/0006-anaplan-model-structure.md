# 0006 · Reading an Anaplan model's structure: the API first, formulas into the graph

**Status:** accepted · **PRD:** 01 FR-1, FR-7, FR-10, FR-15; 04 §3–§4; 05 §2, §5, §6; 07 §1–§2 · **Builds on** ADR 0001, 0003 §5, 0004 and 0005 · **Amended by** ADR 0012 §3a (cell values) and ADR 0016 (ranking)

## Context

Business rules often live in a planning model: a commission rate, a forecast, a quota. LOGIQ needs each in-scope model's structure (modules, line items, formulas, lists and actions) to find where a rule sits and what depends on it. The workspace may also hold models that belong to someone else.

### What the API gives

All paths are under `{api_url}/2/0`. "WA" means the page says a workspace administrator is needed.

| # | Call | Returns | Role |
|---|---|---|---|
| P1 | `GET /models/{m}?modelDetails=true` | The model, with `lastModified` | Model access ([source](https://help.anaplan.com/8baa6c1e-265f-440b-af26-1963fb88474c)) |
| P2 | `GET /models/{m}/modules` | IDs and names | WA ([source](https://help.anaplan.com/82183d8b-f928-4604-a20d-30dbb47aca59)) |
| P3 | `GET /models/{m}/lineItems?includeAll=true` | Each line item's module, formula, format, `appliesTo`, `referencedBy`, summary, time scale and notes | WA; limited to the modules the user can read ([source](https://help.anaplan.com/961428f6-aa1e-4149-8961-6a8a65c14004)) |
| P4 | `GET /workspaces/{w}/models/{m}/lists`, then each list | Properties, parent, item count | WA ([source](https://help.anaplan.com/13c7d130-2db0-4c31-b2b1-0928a7b32cf4)) |
| P5 | `…/actions`, `/imports`, `/exports`, `/processes` | IDs, names and types. **Never an import's target or source.** | Not stated ([source](https://help.anaplan.com/1160a663-3de9-4879-b910-5941a4eeaa89)) |
| P6 | `…/versions` and `…/modelCalendar` | Version names; the fiscal year | WA ([source](https://help.anaplan.com/163d2e53-86a7-42ac-9193-3c7f52d9d5e3)) |
| P7 | Refusals | `403`, or `404` when the user may not see it | ([source](https://help.anaplan.com/62989779-a911-415b-a3b7-6a9241eeab39)) |
| P8 | Limits | 600 requests a minute per tenant. `422` archived, `423` locked, `424` offline. | ([source](https://help.anaplan.com/27b77b79-7db1-4973-953a-fc585969fa43)) |
| P9 | Formula text | `Pay table.Basic pay[LOOKUP: Grade, LOOKUP: Region]`: **unquoted names contain spaces** | ([source](https://help.anaplan.com/f8baa402-606d-4764-a349-d8003fa383be)) |
| P10 | OAuth | No scope finer than "offline access": a token can do what its user can | ADR 0003, A2 and A4 |

So reading structure needs a workspace administrator, the API can't say where an import lands, and Anaplan already reports each line item's dependents, which checks our own parser.

## Decision

### 1. The calls: a fixed list of GETs

- Only models in the project's scope are read: ten requests per model, plus one per list, one at a time.
- **An allow-list of paths in the plugin** refuses anything else before it is sent, including a path naming another model. Files, tasks, list items and every method but GET can't be reached. ADR 0012 §3a adds one call: a module's cell values for a simulation, by code only.
- A refusal or a closed model fails that model's sync with a reason, and isn't retried.

### 2. The plugin SDK: typed attributes, one new method

- `export_config(scope) -> Batch` stays the verb. `inceptiq_sdk/planning.py` adds the kinds `model`, `module`, `line_item`, `list` and `action`, with typed attributes that the plugin builds and core checks.
- **References use Anaplan's IDs,** so a rename keeps the row.
- **Edges:** `contains` (a model to its modules, a module to its line items, a list to its children) and `reads` (a line item to what its formula names, with the role: operand, lookup, select or aggregate).
- **`Connection.revision(resource)`** returns a cheap token that changes when the model may have changed, so an unchanged model costs one request.

### 3. The graph: the same `node` and `edge` tables

The planning kinds share ADR 0005's tables. The code-only columns stay null for them and required for code. **The formula is stored,** in `node.attrs.formula`: there is no source file to read it from, and LOGIQ must read it. It goes when the connection or the model leaves the scope.

### 4. The formula reader: `iq_anaplan/formula.py`

It finds which line items and lists a formula names. It is pure and uses only `re`.
1. One scan splits the text into quoted names, mapping keywords, operators and words.
2. Names are matched against the model's own names, **longest first**, because unquoted names contain spaces.
3. A name that matches nothing is counted as unresolved.
4. **Each result is checked against Anaplan's `referencedBy`.** A link found by both is plain, one found only by us is marked `heuristic`, and one reported only by Anaplan is kept with no role. The counts are shown in the sync's status.

**Limits:** it finds dependencies, not behaviour, so both branches of an `IF` are links. It doesn't see dependencies through subsets, saved views, access drivers, imports or other models. A formula it can't scan counts as `unparsed` and never fails the model.

### 5. The sync

The same job, key, route and status as a repo (ADR 0005 §5): the worker picks the model path from the plugin's category. The same revision and mapper version with the rows still there means `unchanged`. Each failure has a reason a person can act on: `needs_workspace_admin`, `model_not_open`, `no_modules_readable`, `model_archived`, `model_locked`, `model_offline`, `rate_limited`, `embedding_failed` or `upstream`. A CR's risk counts a failed model as unreadable.

### 6. What LOGIQ gets

**`what_it_reads(session, project_id, query)`** in `core/knowledge/plan.py`. Code ranks; the model only reads.
1. **By text:** every line item goes into an in-memory FTS5 table (module, name, notes, formula), ranked by `bm25()`.
2. **By meaning:** the query's embedding against each line item's, keeping those at or above a cosine similarity of 0.64.
3. **Text chooses the models.** Meaning chooses them only when text finds nothing. Inside the chosen models the two lists are fused by reciprocal rank (k = 60), and the top 20 are kept.
4. **Walk** the `reads` links both ways, at most 2 steps and 200 nodes, listed with the reason.

ADR 0016 adds the Linker's areas to this ranking.

**Why text alone wasn't enough, and why meaning doesn't choose first.** Line items rarely use a request's words (`Comm %` against "commission"). On 30 held-out phrasings, run once with the 0.64 floor already fixed on a separate set:

| Ranking | Recall@20 | Right model first |
|---|---|---|
| Text only | 0.56 | 0.57 |
| Text and meaning fully fused | 0.96 | 0.53 |
| **Text chooses, meaning helps (built)** | **0.73** | **0.73** |

Full fusion finds more lines, but it always names some model, even for a request that touches none. The sets are `evals/plan_search/cases.yaml` and `held_out.yaml`.

- **Embeddings** are one vector per line item in `chunk`, made at sync only for text that changed, through the `embed` alias. A failure fails the sync. `IQ_PLAN_EMBEDDINGS=false` turns them off. There is no vector index: an exact scan is enough below about 10,000 rows.
- An embedding orders a list. No figure INCEPTIQ reports comes from one.
- **Risk facts:** `plan_facts` counts a line item's direct and transitive dependents and the modules they sit in, by walking the links at read time to a depth of 10.

### 7. The sandbox models

Five synthetic models, `IQ Comp Plan`, `IQ Forecast`, `IQ Headcount`, `IQ Opex` and `IQ Capex`, whose payloads are recorded in the plugin. Their names are abbreviated the way modellers write them, so the search is tested honestly.

- **`IQ Comp Plan` holds three planted problems for CR-1042:** the plan version is picked by booking date, not close date; the basis reads the amount at close, so nothing reads the amended amount; and credits are summed by deal, so a credit with no deal never counts.
- `IQ Forecast` is also in the change: its expense uses gross bookings. The other three are distractors with nearby words ("credit" as a provision, "closed" on a project).
- **The golden check:** CR-1042's text finds `IQ Comp Plan` first, with its commission lines in the results.

### 8. Security and privacy

- **Read only.** The plugin has no method that sends anything but GET, and declares no write capability.
- **Only the models in scope are read:** core refuses any other before calling the plugin, and the plugin's allow-list refuses it again. A planning connection's scope is never "all", because an administrator's token reaches every model in the workspace.
- **List items are never read:** they hold people's names. Cell values are read only at simulation, by code, never by name.
- Names, notes and formulas are stored as the customer's configuration, shown only inside the project, never logged, and marked as data when a model reads them. With embeddings on, they also go to the embedding provider.

### 9. Not built

Reading a model through its user interface, which could add an import's source and target, and would serve a workspace where the connecting user isn't an administrator.

## Rejected

| Option | Why not |
|---|---|
| Anaplan's `referencedBy` alone | It gives no role, and may not cover lists |
| Our formula reader alone | Its mistakes would go unmeasured |
| The formula reader in `core/` | The formula language is one vendor's |
| Formulas outside Postgres | A bucket and a cleanup job for a few hundred kilobytes |
| Always exporting again | Many requests per CR against one |
