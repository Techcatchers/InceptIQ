# 12 · Frontend guidelines

CI and the git hooks enforce these rules (15), and the editor shows the same results.

## 1. Stack

`web/package-lock.json` has the exact versions.

| Area | Choice |
|---|---|
| Framework | Next.js 16 (App Router, static export), React 19, Node 24 |
| Language | TypeScript 6, strict. Not 7 yet: typescript-eslint doesn't support it. |
| Components | HeroUI 3, built on React Aria and Tailwind 4, wrapped in `web/ui/` |
| Data | TanStack Query, and zod for checking what the API returns |
| Lint and format | ESLint 10, Prettier |
| Tests | Vitest, Testing Library and MSW; Playwright with axe |
| Hygiene | knip: unused files, exports and dependencies. A library is added when it is first imported. |

## 2. The design system and the design gate

**Tokens** are CSS variables in `web/design-system/tokens.css`, from [`DESIGN.md`](../../DESIGN.md): colour, type, spacing, radius, shadow and motion. HeroUI's colours come from the same ones. **No raw hex values, pixel spacing or other fonts in a component.**

**Look:**
- Light theme only. Nothing reacts to `prefers-color-scheme`.
- One accent colour. Status colours are for statuses, and risk colours always come with an icon and a word.
- `rem` for type and spacing, `%`, `fr` and `clamp()` for fluid sizes, `px` only for 1px lines.

**Components:**
- **`web/ui/` is the one home for shared components,** and the only place that imports a UI library. Features import `@/ui/risk-badge`, never HeroUI.
- Something a second feature needs moves to `ui/` in the same change. No local copies of modals, badges, cards or skeletons.
- Import from the file itself: there is no `index.ts`.
- A component is HeroUI's as it is, or HeroUI's with our style. Style it in `ui/`, never where it is used.
- **Skeletons, not spinners,** where the shape is known. `X.skeleton.tsx` sits next to `X.tsx`, uses the same wrappers so nothing moves when data arrives, and is hidden from screen readers.

**A company's name and logo are settings,** never code.

**The design gate** is for a big UI change: a new screen, a new way of interacting, a layout change on more than one page, a new `ui/` component, or a changed token. It:
1. starts as a mock, a clickable HTML page built with the tokens, attached to the issue or pull request and never committed;
2. is approved by a maintainer;
3. is then coded to match.

Copy, fixes and spacing inside existing patterns don't need it.

**Assets** are free to use or made for this project, and each is listed in `web/ATTRIBUTIONS.md` with its source and licence.

## 3. Structure

```
web/
  app/                  # routes only: page, layout, loading, error
  features/<feature>/   # app-frame, auth, contract, integrations, knowledge, profile, requests, simulate
    components/  api.ts  hooks.ts  helpers.ts  *.test.tsx
  ui/                   # the shared components
  lib/                  # facades: api/ (with the generated types), auth/, log, query, dates, numbers
  design-system/        # tokens.css
  e2e/                  # Playwright
  test/                 # fixtures and a mocked API
```

A page component arranges parts and connects data. Pure logic goes in `helpers.ts`, with tests.

## 4. Size and complexity limits

| Rule | Limit |
|---|---|
| Lines in a file, without blanks and comments | **400** (600 in tests) |
| Lines in a function | 80 (warning) |
| Complexity | 12 (warning) |
| Nesting | 4 |
| Parameters | 3; pass an object instead |
| Exported components in a file | 1, except in `ui/` |

They cover copied code too. Only the generated `lib/api/schema.d.ts` is left out.

## 5. Next.js

**The site is a static export.** `next build` writes `web/out/`, and there is no Next.js server except `next dev`. So there are no route handlers, middleware, Server Actions or image optimisation.

- **An ID goes in the query string,** `/requests/?cr=CR-1042`, read inside `<Suspense>`, because a static export can't have routes made at runtime.
- **Each route has** a `loading.tsx` with a skeleton and an `error.tsx`.
- **All data loads in the browser,** through TanStack Query and the typed client. FastAPI is the only backend.
- **While something is running, the page asks again** every few seconds, and stops when it is done.
- **No waterfalls:** start independent requests together, as high in the tree as you can.
- **Same address:** the browser calls `/api/*` on the site's own domain. Locally, `next dev` passes it on.
- **Only `NEXT_PUBLIC_*` values** reach the browser, and never a secret.
- **`react/no-danger` is an error.** What an agent writes is shown as text.
- The site's HTML is never cached; its hashed files are.

## 6. React

- The `react-hooks` rules are errors.
- Don't copy into state what can be computed, and don't use an effect to keep two things in step.
- Memoise only for a problem you measured.
- Don't pass props down more than two levels: use a context for that feature.
- **WCAG 2.2 AA:** everything works from the keyboard with a visible focus, contrast comes from the tokens, and `prefers-reduced-motion` is respected.

## 7. Facades and imports

React, Next.js and zod may be imported anywhere. **Every other library only in its facade,** and ESLint enforces it:

| Library | Only in |
|---|---|
| `@tanstack/react-query` | `lib/query.ts`, `lib/api/` |
| HeroUI, React Aria, `lucide-react`, `tailwind-variants` | `ui/` |
| `@casl/*` | `lib/auth/` |

**The API's types are generated** from its OpenAPI description into `lib/api/schema.d.ts` (`make gen-api`), and CI fails if they differ. A feature's `api.ts` uses the typed client, never `fetch`.

## 8. Sign-in and access

The settings are in 06 §5. In the browser:
- One call to `/api/auth/status` says who you are, for both kinds of sign-in. `<AuthGate>` wraps the app and shows the sign-in form, a refusal or the app.
- **Three roles.** Admins do everything. Editors do everything but settings, integrations and projects. Viewers read. `lib/auth/ability.ts` mirrors the API's own checks, and `<Can>` uses it.
- `logout()` is the one way to sign out.
- The session is an httpOnly cookie, so no token is ever in an address.
- **The API is the real boundary.** The page only hides what you can't use.

## 9. Testing

| Layer | Rules |
|---|---|
| **Unit and component:** Vitest, Testing Library, MSW | Tests sit next to the code. Find things by role or label. The API is mocked from its generated types. |
| **Coverage** | `lib/` and `helpers.ts` at least 90%, features at least 70% |
| **In a browser:** Playwright | `web/e2e/`, with the API's replies served from fixtures or a running stack. **No axe violations.** |
| **Flaky tests** | No fixed waits. A test that fails at random is fixed or removed, never retried forever. |

## 10. Logging

`lib/log.ts` only; `no-console` is an error. It sends the error's class, the page and the place in our scripts, never the message, which can quote someone's data (16 §6).

## 11. Before a pull request

- [ ] `npm run check` passes: lint, types, tests and knip.
- [ ] A new view has a skeleton, an error state and an empty state.
- [ ] A new library has a reason in the pull request, and a facade.
- [ ] A big UI change has an approved mock, and a new asset is in `ATTRIBUTIONS.md`.
- [ ] The quality gates in §13 pass.

## 12. Which component to use

- **A grid you move through cell by cell,** such as the contract's checks, uses HeroUI's `Table`: one tab stop, then the arrow keys.
- **A plain table,** or one whose cells hold links and controls, is `ui/table.tsx`, a real `<table>`, so Tab reaches them.
- **A choice inside a table row** is `ui/select.tsx`, the browser's own.
- **Charts** are bars made with the tokens. The table beside them has the numbers.

## 13. UI quality gates

Every UI change passes these, small ones too. Report each in [`docs/SELF_REVIEW.md`](../SELF_REVIEW.md) §6.

| Gate | Passes when |
|---|---|
| **Looked at** | Someone looked at screenshots of every changed state at **1440, 880 and 390** px wide: nothing overlaps, clips or scrolls sideways |
| **Edges measured** | A repeated list has a browser test that its cells line up at each width. `web/e2e/request-rows.spec.ts` is the pattern. |
| **No shift** | Changing tab or state moves nothing outside what changed |
| **House rules** | It meets `DESIGN.md`'s **Core layout principles** and its **Do's and Don'ts** |
| **Impeccable** | `/impeccable critique` and `/impeccable audit` ran, and each finding is fixed or answered |
| **axe at 0** | No violations on any changed state, and the keyboard works |
| **No new chips** | A new chip, badge or tag marks an exception, and the pull request says which |
