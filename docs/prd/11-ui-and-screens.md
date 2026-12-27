# 11 · Screens

What each page shows. The look is in [`DESIGN.md`](../../DESIGN.md), and the rules for building pages are in [12](12-frontend-guidelines.md). **Light, minimal and calm:** one accent colour, plenty of white space, and a single box as the front door.

## 1. The frame

- **The top bar** has the organization's logo and name, Home, Requests, Approvals with a count of what waits for you, Integrations, and your menu. For admins the menu has Business profile and Knowledge base.
- **The project is chosen on Home,** not in the bar. Pages about one project name it, with "Change on Home". A CR names its own project and never changes the choice. Each browser tab keeps its own.

## 2. Home

```
                 What should we change in Comp plan FY27?
                                          ┈┈┈┈┈┈┈┈┈┈┈┈┈  (choose the project)

        ┌──────────────────────────────────────────────────────────┐
        │ Describe a change, or paste a Jira link                  │
        │ @ Mention                                            ⏎   │
        └──────────────────────────────────────────────────────────┘
          GitHub ●  Jira ●  Database ●

          Recent:  CR-1042 Awaiting answers   CR-1043 Exploring
```

- **The box** takes plain words, a Jira link or key, or a ticket file. Enter sends, Shift+Enter adds a line.
- **@ Mention** brings in up to 3 departments and people. Their questions then go straight to them, and a tagged person signs the contract (ADR 0010, 0014).
- **Suggestions** at the bottom come from the project's own systems (ADR 0009). Choosing one fills the box; nothing is sent.
- A project with nothing connected can't take a request yet, and says so.

## 3. A change request

The header has the full request, its status, how long LOGIQ has been working, and **Stop LOGIQ**. Then tabs:

| Tab | Shows |
|---|---|
| **For you** | What waits for you: questions, approvals, notices |
| **Conversation** | The request, what LOGIQ understood, replies, questions with their choices, and each status with its time |
| **Impact** | What changes behind the scenes, in business words. Under each area, the files, functions and planning line items: why each was chosen, LOGIQ's note, who works on it and whether it has tests. |
| **People** | Who is involved, why, and who signs |
| **Risk** | The level, what drives it, and what wasn't measured |
| **Simulate** | §3.1 |
| **Contract** | A summary, linking to §5 |
| **Timeline** | Every event, and each step's time. Admins can open a model call: what it read, what it returned, and its cost. |

An approved CR has **Request a change**, which starts a follow-up (ADR 0015).

### 3.1 Simulate

- **Combined** opens first: each case with today's result and the new one, and whether the two runs agree, differ or were too close to call.
- **Evaluation** shows both runs side by side, with their scores and the reasons.
- Each case says where its record came from, and each parameter where its value came from: a decision, a line of code, the request, or "assumed".
- **The flow** draws the rule today and after, and steps through one case.
- **Try your own** runs a record you type. **Keep** adds it to the CR.
- Cases signed in earlier contracts run too, marked same or changed.
- **Approve** is for the owner. It waits until the simulation is finished.

## 4. Integrations

- Your project's connections, each with its health, account, what it may read and its last sync. Then what else can be connected.
- **Connecting:** sign in (a database has a form), choose what INCEPTIQ may read, and a health check. Only admins connect.
- **Reconnect needed** shows when a service refused access. Anyone can ask an admin.
- **Jira** also has the filter for issues that become CRs, and those waiting for an owner.
- **A database** lists its tables. Admins can open one to see its columns and five sample rows, and mark personal data.

## 5. The contract

```
 CR-1042 · Behaviour contract v3 · 9f2c…          Signed: Finance ✓ 11:20 · Sales operations, waiting
 BEHAVIOUR   Pay 8% on the net amended value, using the policy in effect when the deal closes.
 DECISIONS   Policy at close · Amended value · Credits reduce the basis (D-0142, reused) · Accelerator 1.5×
 CHECKS                        Planning model      Commission code
   Booked Q4, closed Q1          ✗ policy             ✓
   Amended after close           ✗ amendments         ✗ amendments
   Credit on account             ✓                    ✗ credits
```

- **Header:** the version, the fingerprint, and each signature. A changed decision makes a new version, and it is signed again.
- **Behaviour and decisions:** each with who decided, when, and the evidence.
- **Checks:** scenario by system. A failing cell names the decision it breaks, and opens to the lines read and both results. Before the change is built it is the developers' list; after, it should turn green.
- **Suggested changes:** for the systems that own the rule, to copy. Never applied.
- **History:** every version, with what changed.

## 6. Approvals

`/inbox/` lists what waits for you across CRs. The bell shows the same, plus notices about follow-ups, which don't add to the count.

## 7. The Knowledge base

For admins, from the account menu (ADR 0017): Sources with their health, Browse, Decisions and Contracts.

## 8. The look, in short

- **Type:** Geist, 14 px for body text.
- **Colour:** white, neutral greys and one blue. Status colours are for statuses only. Risk colours always come with an icon and a word.
- **Shape:** small corners, thin borders, almost no shadow.
- **Motion:** little, and none when the system asks for less.
