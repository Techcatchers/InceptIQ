# Architecture decisions

One file per decision that crosses modules or changes a schema. Each says what was decided, why, what it doesn't cover and what was turned down. The numbers and section numbers don't change, because the code points at them (`ADR 0012 §3`).

New here? Read [How INCEPTIQ works](../how-it-works.md) first.

| # | Decision |
|---|---|
| [0001](0001-plugin-sdk-and-registry.md) | Plugins: the SDK they use, and how the core finds them |
| [0002](0002-business-profile-and-github-connect.md) | The business profile, the database, and connecting GitHub |
| [0003](0003-oauth-connectors.md) | One-click connections with OAuth, one per project |
| [0004](0004-cr-loop-and-payout-engine.md) | The change request loop, and the commission engine |
| [0005](0005-code-index.md) | The code index: find the change by text, map its impact with the graph |
| [0006](0006-anaplan-model-structure.md) | Reading a planning model's structure |
| [0007](0007-cr-exploration.md) | Exploring a request: sync, find the code, read it, score the risk |
| [0008](0008-cr-followups.md) | Replies, cancelling, editing and running again |
| [0009](0009-grounded-starter-suggestions.md) | Suggested requests that come from the project itself |
| [0010](0010-requester-first-routing.md) | Questions go to the requester first |
| [0011](0011-jira-integration.md) | Jira: tickets become change requests |
| [0012](0012-protolab-and-pactiq.md) | Simulation from the real logic in a sandbox, and the behaviour contract |
| [0013](0013-database-records.md) | Reading records from a database |
| [0014](0014-business-users-and-sign-off.md) | People, departments and who signs |
| [0015](0015-signed-contracts-as-knowledge.md) | Signed contracts are remembered: follow-ups and regressions |
| [0016](0016-business-language-to-code.md) | From business language to the code it changes |
| [0017](0017-knowledge-base-section.md) | The Knowledge base for admins |
| [0018](0018-code-index-on-object-storage.md) | The code index on object storage, with no clone kept |
| [0019](0019-azure-devops-repos.md) | Azure DevOps Repos |
| [0020](0020-tracing.md) | Tracing |

## Writing one

Copy the shape of any file here: a status line, **Context**, **Decision** in numbered sections, **Rejected** and **Consequences**. Write what is true now, in the present tense. When a decision changes, change its text and leave its section numbers alone; the git history keeps the old version.
