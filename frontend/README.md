# Frontend — AI Smart University Assistant

React 19 + TypeScript + Vite + Tailwind CSS, built against the frozen API contract
`docs/architecture/openapi/openapi.yaml` (Architecture Release V0.2.2). Owner: Mahmoud (Frontend Developer).

## Requirements
- Node.js 20+ (22 LTS recommended) and npm
- Python 3 with PyYAML — only for the contract mock server (`docs/architecture/tools/mock_server.py`)

## Install and run (against the contract mock — no backend needed)

```bash
# terminal 1 — from docs/architecture/
pip install pyyaml
python tools/mock_server.py openapi/openapi.yaml 4010        # Windows with uv:
                                                             # uv run --no-project --with pyyaml python tools/mock_server.py openapi/openapi.yaml 4010

# terminal 2 — from frontend/
npm ci
npm run dev                                                   # http://localhost:5173  (Vite proxies /api → 127.0.0.1:4010)
```

Against the real FastAPI backend instead: `VITE_API_TARGET=http://127.0.0.1:8000 npm run dev`
(PowerShell: `$env:VITE_API_TARGET="http://127.0.0.1:8000"; npm run dev`).

The **⚙ Mock** button (development builds only) selects the mock's named examples (`Prefer: example=…`, Blueprint §8.2)
so every state can be demonstrated: GPA available / unavailable + partial estimate, graduation unresolved,
assistant answered / insufficient / conflicting / degraded, stale saved plan, partial dashboard.

## Scripts

| Command | What it does |
|---|---|
| `npm run dev` | Development server on :5173 |
| `npm run build` | Typecheck + production build to `dist/` |
| `npm run typecheck` | `tsc -b` over app, config and tests |
| `npm run lint` | `oxlint` (React hooks, TypeScript, oxc rules); any warning fails |
| `npm test` | Unit + component tests (Vitest, Testing Library): design tokens + WCAG contrast, status badges/banner, assistant renderer for all six states and GPA panel for both states (from the contract's examples), API client (CSRF, If-Match, 412, 422 field errors, CSRF retry), problem messages, i18n parity, "no client-side academic calculation" guard |
| `npm run test:e2e` | End-to-end tests (Playwright, Chromium) incl. axe WCAG 2.1 AA checks on every page, keyboard and 360 px checks. Starts the contract mock and the dev server automatically; first run `npx playwright install chromium`. On Windows set `MOCK_CMD` if `python` is not on PATH (see `playwright.config.ts`). |
| `npm run gen:fixtures` | Regenerate `src/test/fixtures/contract-examples.json` from the contract's named examples (a test fails if they drift) |
| `npm run gen:api` | Regenerate `src/api/schema.d.ts` from the OpenAPI contract — run whenever the contract changes |

CI: `.github/workflows/frontend-ci.yml` runs contract-drift check, typecheck, lint, unit tests, build, then the E2E suite.

## How the contract is used
- `src/api/schema.d.ts` is generated from `openapi.yaml`; every request and response is typed by it (`openapi-fetch`).
- `src/api/client.ts` sends `X-CSRF-Token` on every unsafe request (except login) and `If-Match` with the strong ETag on edits.
- **412** → the screen shows the Stale Tab banner + **Reload**. A successful write in one tab also flags the other open tabs.
- Errors are RFC 9457 problems; `detail`, `code`, `trace_id` and field errors are shown in the error container.

## Design rules (UI Design Tokens & Component Specs)
- Tokens live only in `tailwind.config.js`: colours, 12/14/16/24/32/40 px type, 8 px grid, 12 px card / 8 px button radius.
  Fonts: Inter (EN), Cairo 800 headings + Almarai 400 body (AR, RTL).
- Every screen has Loading / Empty (+ CTA) / Error (+ Retry) / Stale Tab states (`src/components/States.tsx`).
- Badges always carry a text label; Unresolved uses the hatched pattern.
- **No client-side academic calculations** — GPA, ECTS, percentages, conflicts and plan validity are displayed exactly as returned.
- Assistant output is rendered only from structured fields; insufficient / conflicting / degraded states show no generated text.
- Profile and Admin are wireframe fidelity.

## Structure (Frontend Guidelines §1)
```
src/
  app/          App (router + providers), AppShell (nav, skip link, toast), AuthProvider, RouteErrorBoundary, DevPanel (dev only)
  api/          schema.d.ts (generated, never edited), client.ts (openapi-fetch + CSRF + If-Match + problems + CSRF retry),
                useResource.ts (loading/error/ready + Stale Tab), authContext.ts
  design/       global.css (tokens themselves live in tailwind.config.js)
  components/   shared presentational parts: ui (Button, Field, Card, Table), AsyncForm, Banner, StatusBadge + tone,
                States (Loading / Empty / Error / Stale), ConfirmDialog, GpaFigure, Notices, Toast
  features/     one folder per area, each with its page(s) and copy.ts (EN/AR wording, reviewable by UX):
                auth, dashboard, records, timetable, gpa, graduation, assistant, planner, profile, admin
  lib/          problems.ts — the single problem-code → message map
  i18n/         shared strings (states, badges, problems), language provider, useT / useCopy
  test/         fixtures generated from the contract's named examples (npm run gen:fixtures)
  __tests__/    unit and component tests (Vitest + Testing Library)
e2e/            Playwright end-to-end + axe accessibility tests
```
Rules followed: a feature imports only from `components/`, `api/`, `lib/`, `i18n/`; no feature imports another feature; no barrel files.
