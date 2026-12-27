# 0011 · Jira: read a project's issues, and turn the matching ones into requests

**Status:** accepted · **PRD:** 01 FR-1, FR-2, FR-18; 04 §1–§4; 05 §2, §3, §6; 07 §1 · **Builds on** ADR 0001, 0003, 0005, 0006, 0008 §1 and 0010

## Context

Many changes start as a ticket. InceptIQ should pick them up within a minute, keep the reporter as the requester, and give each ticket one CR however often it is read.

**What Atlassian documents:** each refresh returns a new refresh token and ends the old one, after a 10-minute grace; an unused refresh token expires after 90 days; one sign-in may cover several sites; and an OAuth app's webhooks need a public address, expire after 30 days and run without a user.

## Decision

### 1. The plugin: connect, scope and health

- **Scopes:** `read:jira-work`, `read:jira-user` and `offline_access`. **No write scope.**
- **It uses the same connect flow as every OAuth plugin** (ADR 0003). The scope step lists every project on every site the user granted, grouped by site.
- **Reads are GET only, on an allow-list** in the plugin. Nothing else reaches Atlassian.
- Two projects with the same key on different sites can't both be in one InceptIQ project.
- Requests run one at a time per project, and wait when Atlassian says to.

### 2. What is read, and what never is

- An issue's summary, description (as plain text, at most 10,000 characters), status, type, components, reporter, links and its 50 newest comments, plus the project's components. They are `node` rows, like a file or a line item.
- **Never stored:** emails, avatars, watchers, work logs, attachments, change history, custom fields, issues with a security level, or comments with restricted visibility.
- **Whose view it is:** reads use the connecting admin's access, so project members see what that admin can see.

### 3. Freshness: poll every 30 seconds

A cron queues a sync for each project in scope, on its own queue, so a long code index never delays it. A normal tick asks only for what changed since the last one. A full read runs when the scope is saved and on "Sync now". A deleted issue goes at the next full read.

Polling needs no public address, so it works on a laptop. A webhook would only say "read now", and can be added as a trigger.

### 4. Which issues become requests

- **The project's own filter,** written in Jira's query language and checked with Jira when it is saved, with the number of matches. Without one, tickets are read as context only.
- **Only issues updated after the filter was saved,** and at most 10 new CRs per tick, so saving it never turns a backlog into CRs.
- The marker moves forward only past what was accepted, so a failed tick is read again.

### 5. From a ticket to a CR

- **The owner is the reporter,** matched by their Jira account. When nobody matches, the ticket is **held** and shown on the connection page, never given to someone else.
- **One CR per ticket,** by a unique key on project, system and issue. Reading it twice, or pasting it and then matching it, gives the same CR.
- **An edit or a comment by the owner is a reply** (ADR 0008 §1), counted once. Anyone else's text is stored in the index only.
- Text that is one ticket key or link opens a CR from that ticket. A ticket can also be attached while the request keeps the text as typed.
- The sync sits below the request code, so it hands tickets over through a hook, one transaction per item.

### 6. The screens

The connection page has "Make CRs from" (the filter), "Waiting for an owner" (held tickets, with a person picker), and a list of changes that arrived too late to be read. A CR links back to its ticket.

### 7. Storage

`cr.external_system`, `external_key` and `external_url`, all set or all empty, unique per project.

### 8. No vendor name in core

Core sees a category (`tickets`) and an opaque filter. Everything that says Jira is in `plugins/jira/` and the web's catalogue.

### 9. Writing back, later

Attaching a contract to its ticket needs one more scope, a reconnect, and a list of sites that may be written to. Nothing above changes for it.

### 10. Tests

`synthetic/jira_tickets.py` holds the sample tickets, and the plugin replays recorded responses, so CI never calls Jira. An optional live test (`-m live`) reads your own site with your own token.

## Rejected

| Option | Why not |
|---|---|
| Webhooks first | They need a public address, a signature check and a renewal every 30 days, and then a read as the user anyway |
| A second job for making CRs | Two readers of the same tickets, with two markers |
| A CR for every match when the filter is saved | One filter could start hundreds of runs |
| Matching the reporter by email | Atlassian hides most emails from apps |
| Links as graph edges | A linked issue outside the scope would point nowhere |
