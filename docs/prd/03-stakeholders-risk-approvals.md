# 03 · People, risk and approvals

## 1. Who gets involved

It is worked out by code (`core/risk`), and every entry has a reason, "not involved" included.

1. **People and departments** are set by an admin (ADR 0014). Departments are one list for the organization. Each project has its people, their departments, and who may sign for each. There are no fixed roles.
2. **A question's department.** A question's key has an area, such as `crm.deal`. LOGIQ's Matcher picks the project's department for it, code checks the pick, and it is remembered. If none fits, or two fit equally, the question goes to the requester.
3. **Who wrote the code.** CODEOWNERS and the commit history say who works on the files a change touches. Impact shows them.
4. **A department brought in by risk.** Some minimum levels name an area (§2.3), and the same Matcher finds its department.
5. **The result:**

   | | Who |
   |---|---|
   | Accountable | The owner of the request |
   | Responsible | The people who own the code it touches |
   | Consulted | Each department a question was asked of or that was mentioned, and each person tagged |
   | By policy | A department that a risk minimum brought in |
   | Not involved | Every other department, with the reason |

6. **The risk level itself brings in nobody.**
7. **Access is separate.** Viewer, editor and admin say what someone may do in the app, never who is asked or who signs.

## 2. Risk

### 2.1 The kind of change sets a minimum

| Kind | At least | Typical time |
|---|---|---|
| A value in configuration or data | Very Low | days |
| Logic in existing code | Low | 1–3 weeks |
| A new capability | Medium | weeks |
| An added column or table | Medium | weeks |
| A changed integration | Medium | weeks |
| A destructive schema change or data migration | High | 1–3 months |
| A new platform, framework or vendor | Very High | months to years |

### 2.2 The score

LOGIQ proposes the kind of change and quotes the facts. Everything after that is code (`core/risk/rubric.py`), so the same evidence always gives the same level.

**Impact** (1–5) is the highest of what was measured: the systems touched, how critical it is (customers can see it; financial statements or a sensitive attribute) and how hard it is to undo. **Likelihood** (1–5) is the rounded average of what was measured:

| Factor | Measured by | Scores 1, 2, 3, 4 up to |
|---|---|---|
| Systems (impact) | Connections with a file in the impact set | 1, 2, 4, 6 |
| Complexity | The most commits to one file in a year, or the most callers of one function | 2, 5, 12, 24 · 2, 5, 10, 25 |
| Open answers | Questions not settled | 0, 2, 5, 9 |
| Tests | Share of files that no test reaches (%) | 0, 25, 50, 75 |
| Past defects | Fix commits in a year | 0, 2, 5, 10 |
| Coordination | Teams that own the files | 1, 2, 3, 4 |

Above the last number, the score is 5. An organization can set its own. **Something that wasn't measured is named and left out, never counted as zero.** Money and people affected are in the design, and aren't measured yet.

| Impact × likelihood | Level |
|---|---|
| up to 4 | Very Low |
| 5–8 | Low |
| 9–12 | Medium |
| 15–16 | High |
| 20–25 | Very High |

### 2.3 Minimums and phases

**A minimum can only raise the level:**
- the kind of change (§2.1);
- a change to what employees are paid: at least Medium;
- a change to figures in the financial statements: at least High;
- a sensitive attribute, such as age or gender: at least High;
- any system that couldn't be read, or was read and not linked to the request, raises it one step.

The middle three also bring in the department that owns that area. If no department matches, the owner is told.

**The level is worked out** from the text, again after exploring, and again whenever the fingerprint changes. It is **provisional** until the contract closes, and then **final**.

### 2.4 The card

The level with an icon and a word, up to 3 drivers with their evidence, the minimums that applied, what wasn't measured, a typical time, and whether it is provisional.

## 3. Approvals

- **The owner approves the behaviour:** "these results are what I meant".
- **Every department the CR involved signs,** through any one of its people who may. A department counts once a question was asked of it or it was mentioned, or a minimum brought it in.
- **Every person the owner tagged signs too.**
- **People who signed an earlier contract sign again** if this change alters what they signed. Otherwise they are told (ADR 0015).
- **With nobody else involved,** the contract closes at the owner's approval, at any risk level. It says so plainly.
- **Signatures belong to a fingerprint,** so a changed decision or kept record resets them.
- **An answer the owner gave for another department** must be approved by that department before the contract closes (ADR 0010).

Alerts are in the app: For you, and the bell.
