# 0012 · PROTOLAB and PACTIQ: simulate from the real logic, then sign what was simulated

**Status:** accepted · **PRD:** 01 FR-9, FR-10, FR-13, FR-16; 02 §1, §2, §5; 03 §2–§3; 05 §2; 06; 08 E11–E13; 11 §3, §5; 14 · **Builds on** ADR 0004 to 0011 and 0013 · **Extended by** ADR 0014 (signers) and 0015 (earlier contracts)

## Context

A business rule change should be seen working on real cases before anyone builds it. A hand-written engine does that for one rule (the commission example, ADR 0004 §6), but a request can be about any rule. PROTOLAB reads the logic InceptIQ has already indexed (code functions, planning formulas), and **writes small programs that a sandbox runs**: one for today, one for after the change. Every figure comes from running code.

Two things follow. Code written by a model is untrusted, so it needs a sandbox. And two models may read one rule differently, so differences are shown and settled, not hidden.

## Decision

### 1. What it covers

- Any request, on code and planning models, with records read from a connected system or generated.
- The behaviour contract: what was simulated, the decisions behind it, and who signed.
- Suggested changes for the systems that own the rule. **They are never applied.**
- Checking later that what was built does what was signed ("act 6").

The commission engine stays as an oracle for the evals. Running the business's own system isn't part of this.

### 2. The sandbox

**What it defends against:** the program and the records are both untrusted, because a code comment, a planning note or a ticket can steer what a model writes. The sandbox holds no secret and has no way out, and its output is treated as data.

- **The service** (`sandbox/`, standard library only) runs in a read-only container as a normal user, with no capabilities, no volumes, no environment file, and limits on memory, processors and processes. Its network is internal and shared only with the worker.
- **Each run is a new process** with an empty environment, a temporary folder, a 2 s processor limit, 256 MB of memory and a 5 s wall clock. An audit hook refuses sockets, new processes and files outside its folder.
- **Before sending, code checks the program:** a short allow-list of imports, no reflection, and **no number other than 0, 1 and −1**. Every other constant must be a named parameter with a source (§3). Only the numbers that count a trace's steps are exempt, inside the step itself.
- Reading today's date is allowed: dates are part of many business rules.
- **`core/sandbox.py` is the only way in.** Its result must match the declared outputs, or the call failed.
- **The sandbox reports which fields each run read,** so code, not the model, knows what the logic used.

The number check guides an honest model; it isn't a security control. Security rests on the container and the process limits.

### 3. What PROTOLAB writes

**The frame,** from the request, the decisions, the open questions, the chosen functions and formulas: what a record looks like, the outputs, every parameter with its source, sample records, the scenarios (normal, boundary and exception), any new structure the change needs, and a statement in plain words.

**The logic,** per system: two programs, today (`as_is`) and after (`to_be`), each `run(record, params) -> {outputs, trace}`, with the lines they rest on, whether a change is needed, and a suggested change. The trace names each step in plain words, with values the program computed.

**Code accepts a frame or a program only if these checks hold.** A failure earns one retry with the problems listed.

| Check | What it requires |
|---|---|
| 1. Cites | Every reference was sent, and a parameter's value appears in its cited line, decision or quote |
| 2. The program and records | It passes the sandbox's check, and the records fit the record's shape |
| 3. Boundaries | A boundary case sits on a parameter's value, or one unit away as code works it out |
| 4. It runs | Both programs run on every record and return the declared outputs, and every trace step points at something real |
| 5. Claims | A scenario that claims to test a decision gives a different result when the decision changes; otherwise the claim is dropped and the scenario stays. A run where no claim holds and no figure changes is refused. |
| 6. Drafts | A patch matches the sent code line for line, a formula uses only known names, and neither adds a number of its own. A bad draft is dropped and the program stays. |
| 7. Decided values | Every answered parameter comes back with the same name and value |
| 8. No figure in the text | Every number in a title, statement or label is a parameter's value, or is in the request or a decision |
| 9. New structure | Types come from a fixed list, and names and keys exist or are proposed |
| 10. Signed terms | What an earlier contract settled keeps its name and value (ADR 0015 §4) |
| 11. Constants | Each constant the cited code computes with is a cited parameter |
| 12. Today is complete | Today's program uses each field and constant the cited code reads |

On the last try, checks 11 and 12 don't refuse the run: the gap is kept, counts against that run when one is chosen, and is shown.

- **Money** is whole cents with a currency stated by a source. With none, it is shown as "currency not stated". Records may each have their own currency, and nothing is added up across currencies.
- **Rounding** is a rule the change states. The after program returns full precision and code applies the rule. Today's figures are never rounded by it, so they show what today's system really gives.
- **A request that only asks "what if"** gets a simulation and no suggested change.
- **What stays as it is, is sent too:** a function the change leaves alone but whose result it uses is sent, marked as unchanged, so today's figures are complete.

### 3a. Where records come from

| Source | How |
|---|---|
| A connected database (ADR 0013) | The frame maps its fields to tables; code builds and checks the query |
| A connected planning model | One read of a module's cells, by item code, never by name; text items are dropped |
| Kept by a person | Typed in "Try your own" and kept with the CR |
| Generated | Written by the model, at most 40, for scenarios no system returned rows for |

- **Rows from a system never reach a model.** Only names and types do.
- At most 500 rows are read per simulation. The more relevant source is read first, as worked out by code.
- A refused or empty read falls back to a generated record, and the screen says so. Each field shows where it came from.
- Records are stored with the simulation, so it can be replayed without the system.

### 3b. Suggested changes

| Kind | For | Written by | Tested by |
|---|---|---|---|
| `code` | A cited function | The model, as a patch (check 6) | The scenarios' inputs and outputs |
| `planning_formula` | An existing line item | The model (check 6) | Expected values |
| `planning_model` | New modules, line items or lists | Code, from the proposed structure | Expected values |
| `db_schema` | New tables, columns or keys | The database plugin, from the proposed structure | Queries that must return no rows |

- **Change the logic where it lives, and nowhere else.** A system that only passes a value on gets no draft; it is only expected to match.
- **New structure is typed and simulated.** A field that no system holds is a proposed object in the system that will own it. Today's program never sees it.
- Code writes the structural drafts, so what is suggested can't differ from what was simulated, and no model writes SQL.

### 3c. The change flow

`core/cr/flow.py` builds a graph from the stored simulation when it is read: the request, the systems and objects the programs touched, the parameters and the outputs, with today and after side by side. A person can step through one scenario and see both values at each step. Nothing in it is written by a model.

### 4. The fingerprint, and keeping a record

- **A simulation belongs to a fingerprint** (the CR's decisions and kept records). Generated records, results and programs are never part of it, so a second run never undoes a signature. A changed decision does move it, and PROTOLAB runs again.
- **Approving pins the simulation the person saw.**
- **Try your own:** type a record, and both programs run on it. No model is called and nothing is stored.
- **Keep** adds that record to the CR's scenarios (at most 10). It moves the fingerprint, so signatures reset. The stored programs run on it again with no model call. A record read from a system can't be kept, because kept records are sent to later frames.

### 5. The guess check

A parameter nobody decided is **assumed**, and the frame gives its other possible values. Code runs the after programs with each one. If another value changes a result, LOGIQ asks the question, with each option's effect. A parameter that changes nothing is listed as such.
- **At most one round of questions per CR.** After it, a guess that still matters is named in the contract as "assumed, not decided".
- An answer is bound to its parameter, so a later frame can't ask it again under another name.

### 6. Checking what was built

- **A cell** is one scenario in one system: today's output there against the contract's. It passes, fails, or wasn't run, with a reason. A failing cell names the decisions behind it.
- The table is worked out at simulation, frozen when the contract is signed, and refreshed by **Run checks**.
- **After the system changes,** Run checks sees a newer commit or revision and queues a second look (`rederive`): the same functions at the new version, read again by both models on the contract's own frame and records. The system's cells are replaced with the new results. Unchanged functions keep their cells and cost nothing.
- A system that waits for proposed structure isn't run until the structure exists, and then code compares the two.
- If the functions are gone, the readers disagree, or a sync fails, the cell says so. It never passes by default.

### 7. Data

- `simulation`: the frame, the records with their sources, both runs, the cells, the evaluation and the picks.
- `contract`: one row per version, with the behaviour, parameters, decisions, drafts, signers and checks, pinned to a simulation and the hash of its programs. A fingerprint has one version that isn't superseded.
- `example.cr_id`: set for a kept record, empty for a project's own example.
- Signatures are `contract_signed` events.

### 8. How it fits the request's loop

#### 8.1 Statuses
The table of PRD 02 §2 doesn't change. Approving moves `in_business_review → awaiting_approvals`, and closing moves it to `approved_for_dev`. A changed fingerprint goes back to review.

#### 8.2 Approving
Every refusal comes before any write: the wrong person, an old fingerprint, a simulation that is still running, a guess that is still open, or a simulation where nothing held. Then the event, the contract and the move are one commit. Building is safe to repeat for the same fingerprint.

#### 8.3 Signing
ADR 0014 §4 says who signs. The contract closes when everyone has and no stated rule waits. The risk level becomes final and the checks are frozen then, with no model call. `contract` never imports `loop`, and only the simulation code may import `core.sandbox`.

#### 8.4 Resets
A changed fingerprint supersedes a version in sign-off, returns the CR to review, and reopens it if a blocking question is open.

#### 8.5 The queue
A simulation is queued after each step that may need one. The key holds the CR and fingerprint, so several changes at once make one run.

#### 8.6 Cards
For you shows who still has to sign, and the People tab says who signs what.

#### 8.7 What an option means
`core/cr/pricing.py` fills each open question's options from the simulation: the figure, its spread, and the share of records it changes. Questions are ranked by that share, which needs no unit. **Questions asked before the first simulation have no figures.** A figure from an older fingerprint is hidden and called out as old. The work is limited to 6 options and 900 sandbox calls per question.

### 9. The API

`GET …/simulation` serves the whole result. Running again is for the owner or an admin, trying a record is for anyone on the project, and keeping one is for editors. Approve, Contract, Sign and Run checks have their own routes. Run checks answers 202 while a second look is pending.

### 10. Evals

`evals/protolab/` has development cases across several domains (commission, pricing, tax, stock, leave, a planning formula, a request no system implements), held-out cases in other domains, and hostile ones: an instruction in a ticket or a comment, and programs that try the network, a password file, a fork, an endless loop or 10 MB of output. Metrics are code. The strict ones allow no miss: figures only from execution, valid cites, no escape from the sandbox, and an exact match with the commission engine. Results are in `core/agents/protolab/README.md`.

### 12. Two generators and an evaluator

#### 12.1 Why
Two runs of one model mostly agree with themselves, and voting between different models punishes honest disagreement. So there are two generators from different vendors, a blind evaluator, and code that picks.

#### 12.2 The run
1. Run 1 writes the frame.
2. In parallel: Run 1's programs, Run 2's programs, and Run 2's own cases.
3. Code joins the cases, and **both programs run on all of them.**
4. A run that fails a check after its retry is out for that system. If one run is left, it stands alone and is marked `single`.
5. The evaluator scores both runs, twice, with the labels swapped.
6. Code picks one run per system (§12.7). A close call becomes a question (§12.8).

#### 12.3 Models
Run 1 is `workhorse`, Run 2 is `crosscheck` and the evaluator is `evaluator`, all by alias in `config/models.yaml`. The evaluator is never the same model as either generator, and never sees which is which.

#### 12.4 Two sets of cases, one frame
The frame's shape (fields, outputs, parameters) is Run 1's, because two programs can be compared only when they read the same names. **Each run writes its own cases.** Code checks Run 2's against the frame, renames them `R2-01` and on, and drops duplicates. If they are refused twice, the simulation goes on with Run 1's. If Run 1's frame is refused twice, Run 2 writes it and Run 1 writes the cases.

#### 12.5 What the evaluator sees
A typed input that code builds: the request, decisions, sources, cases, and for each run its checks, cites, fields read, plain-language lines, outputs and draft. **It never sees** the programs' text, a row from a connected system or a result computed on one, a model's name, or time and cost.

#### 12.6 How it scores
Each section gets 0 to 4 on a fixed scale: logic, parameters, edge cases, explanation and draft. Code checks the reply: every system and section once, picks that match the scores, and no figure in a reason. Scoring on a scale, and swapping the labels, guard against favouring a position. A section whose winner changes with the order is a tie. If the evaluator fails twice, code decides without it.

#### 12.7 The pick, in code
Two results differ only if the gap is more than one unit (a cent, for money) and more than 0.5%. A date, a count or a yes/no differs on any change.

| Verdict | When | Used |
|---|---|---|
| `single` | One run passed | That run |
| `agree` | No result differs | The higher total score |
| `clear` | Results differ, and one run scores more than 2 points higher on logic, parameters and edge cases | The higher one, with the other's figure beside it |
| `close_call` | Results differ and the scores are close, or there is no evaluation | Nothing, until someone answers |

A system's programs always come from one run, never mixed. Explanations and drafts never decide a figure.

#### 12.8 A close call is a question
"The two runs read this system differently on 3 cases. Which is right?" Each run's reading is an option with its figures, and a person can write another. Choosing a run uses its stored programs, with no model call. Close calls share the CR's one round of questions with the guess check. If nobody settles one, its differing cases are left out of the contract, by name.

#### 12.9 What follows from the picks
The guess check, prices, flow and drafts use the picked run. A guess counts when another value changes a result in every run that passed, each compared with itself. When a system is read again after signing, a close difference is reported as "disagree", because nobody is asked by then.

#### 12.10 Stored, and measured
`simulation` keeps Run 2's cases, both evaluations and the picks. The evaluator has its own eval set of labelled pairs: a correct program against one with a single planted mistake, half on each side, so a bias towards one generator shows. The main set also measures how alike the results are across repeated runs.

#### 12.12 On the screen
Simulate opens on the combined result: every case, whether the runs agree, and which run was used and why. Another view shows both runs side by side with their scores.

#### 12.14 The switch
| Row | Rule |
|---|---|
| 5 | A close call left out after the round drops only the cases that differ |
| 7 | Two runs are on by default (`agent.TWO_RUNS`). Three runs with a vote remain for reading older rows and as the eval's control (`IQ_EVAL_TWO_RUNS=0`). |

#### 12.15 While the evaluator scores
When both runs have finished, their results are stored and shown at once, marked provisional: figures the runs agree on, and both figures where they don't. **Nothing can be approved, kept or tried until the evaluator is done.** The provisional copy is a separate column, cleared at the end, so no other reader can mistake it for a finished simulation.

## Rejected

| Option | Why not |
|---|---|
| A model states the result | It can't be checked or repeated |
| Run the program inside the worker | The worker holds the database's credentials |
| WebAssembly instead of a container | A second runtime, and slower to start |
| Three runs and a vote | Two of them were the same model agreeing with itself |
| Two full frames, matched afterwards | Only a model could match them, and nothing could check it |
| The evaluator picks the winner | Scores on a fixed scale can be checked; a preference can't |
| Hide a disagreement behind the better score | The signer should know |

## Consequences

- Records and names from connected systems stay out of prompts, so a sample a person wants a model to use has to be typed.
- A simulation takes minutes, not seconds.
- The remaining risk is an escape from a locked-down container. In the cloud, a second layer of isolation helps.
