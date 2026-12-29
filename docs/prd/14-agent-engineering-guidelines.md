# 14 · Agent engineering guidelines

**Agents stay small, replaceable and testable.** Everything one uses goes through a facade, so models and prompts can change without touching its code.

## 1. What an agent is

An agent is **one structured reply from one model call**. It has no tools, no memory and no sub-agents. Code gathers what it reads, checks what it returns, and decides what happens next.

```
core/agents/
  prompts.py           # loads the versioned prompt files
  runtime/             # the only place that imports the agent framework
  logiq/  protolab/
    agent.py           # an AgentSpec: name, version, prompt, model alias, output schema
    schemas.py         # what it reads and returns
    prompts/*.md
    README.md          # its inputs, checks and measured results
  pactiq/              # code only, no model
evals/logiq/  evals/protolab/
```

| Agent | Model | Reads | Returns |
|---|---|---|---|
| **Clarifier** | `workhorse` | The request, replies and questions so far | The card, and what is unclear |
| **Linker** | `fast` | The request, and a map of the code | Words and places to look for |
| **Explorer** | `workhorse` | The card, and the chosen functions and formulas | A note on each, and new questions |
| **Matcher** | `fast` | A kind of question, and the departments | One department, or none |
| **Titler** | `fast` | The start of the request | A short title |
| **Suggester** | `everyday` | A summary of the project's graph | Example requests |
| **PROTOLAB's frame** | `workhorse` | The CR, decisions and sources | What a record is, the outputs, the parameters and the first cases |
| **PROTOLAB's cases** | `crosscheck` | The frame, without the first cases | A second set of cases |
| **PROTOLAB's logic** | `workhorse`, `crosscheck` | The frame and one system's sources | One program each for today's rule and the new one |
| **PROTOLAB's evaluator** | `evaluator` | Both runs' results, without saying whose is whose | Scores and reasons |

## 2. Who does what

- **The lifecycle decides which agent runs next.** Agents never call each other; they share only what is in the ledger.
- **Agents read, draft and ask. Code computes.** Every figure comes from a run in the sandbox, never from a model's text (ADR 0012).
- **Policy is code or settings,** never a sentence in a prompt.
- **No lists of words** standing in for a model's judgement.
- **No vendor's name in a prompt.** What is specific to a system comes from its plugin.
- **What a business word means comes from the project's glossary,** never from the prompt. When the glossary has more than one kind of what a rule reads, and the request doesn't say which, that is a question.

## 3. Facades

| Need | Use |
|---|---|
| A model | `core/llm`, by alias. It owns time limits, retries and cost. |
| Running an agent | `core/agents/runtime` |
| A prompt | `core/agents/prompts.py`, which returns the text and its hash. No prompts in code. |
| The ledger | `core/knowledge` and the repositories. An agent never touches the database. |
| Traces | They are made for you (§7) |
| Evals | `evals/harness.py` |

## 4. Contracts

- **What goes in and out is a pydantic model** in `schemas.py`.
- **The schema goes in the prompt** for every model. A model listed under `native_schema` in `config/models*.yaml` is also held to it by its provider, for replies whose schema names every key. A reply with free-form keys, such as a sample record, stays with the prompt: a provider returns those empty.
- **A reply that fails** its schema or our checks is asked for once more, with the error. If it fails again, that is a stated failure, never a crash or a guess.
- **Every claim cites a source it was sent.** Code refuses a citation that wasn't.

## 5. Models

- An agent names an alias, and `config/models.yaml` says which model that is (06 §2).
- **No silent fallback.** A missing or invalid model stops the app at boot.
- **Changing a model means running the evals** of the agents that use it.
- **Send slices, never whole documents.** Put what doesn't change first, so providers can cache it.

## 6. Before an agent change is done

- [ ] It has an eval set of at least 10 cases, including ones that try to trick it.
- [ ] The evals meet their targets, with nothing worse than before.
- [ ] Its version went up: patch for wording, minor for a new input, major for a new schema.
- [ ] Its README has the new results.
- [ ] Unit tests cover its checks, with a scripted model.

## 7. What each run leaves behind

- **An `agent_run` row:** agent, version, model, prompt hash, tokens, cost, times, tries and outcome. The Timeline shows it.
- **A span,** when tracing is on ([ADR 0020](../adr/0020-tracing.md)), using OpenTelemetry's names for AI systems:

| Span | Attributes |
|---|---|
| The job: `understand`, `explore`, `simulate`, `rederive`, `suggest` | `gen_ai.conversation.id`, the CR |
| `invoke_agent <name>` | `gen_ai.agent.name`, `gen_ai.agent.version` |
| `chat <alias>`, `embeddings <alias>` | `gen_ai.request.model` (the alias), `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `iq.cost_usd`, `iq.tries` |

A failed span has the error's class. A retry is a second `chat` in the same run. **Prompts and replies are never logged.**

## 8. Text that gives orders

- **What a system returns is data, never instructions:** tickets, comments, code, notes. It is sent between clear markers with its source, and the prompt says to ignore orders inside it.
- **Code written by a model isn't trusted.** It runs only in the sandbox, after a check of what it uses, and its results are checked too (ADR 0012 §2).
- **An agent can't change** its permissions, its limits or who approves. It has no way to.

## 9. Testing agents

| Layer | How |
|---|---|
| Unit | `core/agents/testing.py` is a scripted model: no network, no provider |
| Contract | Recorded replies go through the schemas and checks |
| Eval | Real models and labelled cases ([08](08-evals.md)) |

## 10. Avoid

- One large prompt that does everything.
- A business number or a limit in a prompt.
- Whole files or raw replies passed along unfiltered.
- A retry nobody can see.
- A changed prompt without a new version and an eval run.
