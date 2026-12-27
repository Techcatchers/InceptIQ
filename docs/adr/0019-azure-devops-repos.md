# 0019 · Azure DevOps Repos: a second code host, by Microsoft sign-in or an access token

**Status:** accepted · **PRD:** 04 §2.1, §3, §4, §6; 05; 13 §5 · **Builds on** ADR 0001, 0003, 0005, 0013 §2 and 0018

## Context

GitHub was the only code host. Azure DevOps signs in through Microsoft Entra, and some organizations need an administrator to approve that. So it also needs a second way in, and its repo names have three parts and may contain spaces.

## Decision

### 1. One plugin, two ways to sign in

- **Microsoft sign-in is the main route.** A **personal access token** with Code (Read) is the fallback, pasted by an admin.
- The manifest gains `fallback_auth`: a plugin with OAuth may also accept a pasted key. Any plugin can use it.
- **Which route a connection used is already on its row:** `details` is set only for a pasted key. Connecting by one route clears the other's tokens or secrets.
- With no Microsoft app configured, the token route works alone. Setting only one of the client ID and secret is refused at boot.
- `IQ_PLUGIN_AZURE_DEVOPS_SIGN_IN_TENANT` can name one Entra tenant, for guest accounts.

| | Microsoft sign-in | Access token |
|---|---|---|
| Renewal | Refreshed on use | By hand, when it expires |
| When access ends | The connection asks to be reconnected | The next check fails and asks for a new token |
| Scope | Read-only by the grant | Can't be checked. InceptIQ only reads, but a broader token is accepted. |

### 2. The reference is `org/project/repo`

- Names are kept as Azure DevOps shows them, spaces included, because people and models see them as labels.
- `workspace.repo_dir` maps a reference to a folder: a plain `owner/name` keeps its readable folder, and anything else gets a hash.
- One sign-in lists the repos of every organization the account reaches, grouped by project. An admin picks which to read.
- A renamed project or repo has to be picked again.

### 3. Microsoft sign-in

The standard authorization-code flow, with an account picker. It asks for the read scopes for code and profile, and offline access. An account with no Azure DevOps organization is refused, with a link to the token route.

### 4. What it calls

- REST 7.1, **GET only**: the profile and its organizations, repositories, one repository, and the head of its default branch.
- A sign-in page returned in place of JSON is treated as refused access. Redirects are never followed.
- An organization that refuses the account is skipped and counted in the connection's health.
- The clone address is built from the reference, never taken from a response. Credentials travel only in a header, never in an address, a log or an error.

### 6. Owners and authors

Azure DevOps has no CODEOWNERS file, so none is read. Impact shows recent authors from the git history (ADR 0007).

### 7. Links to a line

`line_url` builds the address from the reference, the commit, the path and the lines, with no request.

### 11. On the screen

The connect step offers Microsoft sign-in, with a quiet link to use a token. The token's page says who set it, and offers to paste a new one or to move to Microsoft sign-in. Refusals are worded by InceptIQ, never copied from the service.

## Rejected

| Option | Why not |
|---|---|
| Two plugins, one per route | Two tiles for one system, and the same repo could be indexed twice |
| A list of auth kinds in the manifest | Every place that checks it would change, for one optional field |
| References by ID | They survive a rename, but people and models would read IDs |
| The full-access scope | Reading is enough |

## Consequences

- A second code host with no change to exploration, simulation or checks.
- A reference is not always `owner/name`: the core treats it as opaque text.
- The Entra app's secret expires and has to be renewed by whoever runs InceptIQ.
