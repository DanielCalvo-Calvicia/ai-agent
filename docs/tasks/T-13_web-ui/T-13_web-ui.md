# T-13 — `web_ui`: a developer web project to see the configuration and follow every message live

| | |
|---|---|
| Status | **done 2026-12-02: T-13.1 to T-13.15 done and verified (see the report in [T-13.15](T-13.15_verification.md))**; nothing is committed |
| Kind | epic |
| Parent | project |
| Depends on | T-12 (built; its verification T-12.24 is not needed) |
| Blocks | — |
| Branch | `feature_ui_web` (from `origin/feature`); **nothing is committed until the maintainer asks** (Q15-36 A) |

> Source: [PR-007](../../proposals/PR-007-web-ui.md) and [Q15](../../setup/questionnaires/Q15_web-ui.md); decision in [ADR-023](../../decisions/ADR-023-web-ui.md).

## Goal

1. The **service** gets four optional, switched-off-by-default groups of internal routes (admin, docs, dashboard, traces), a bounded in-memory trace of every message and the dashboard views. With every switch unset the service answers and starts as today (except that `/docs` and `/admin` now need their switch), and **production exposes none**.
2. A new **web project** `web_ui/`, with the stack and the structure of the other web projects (Next.js, React, TypeScript, Tailwind with shadcn/ui, zod, Vitest, dependency-cruiser, layer-first hexagonal layout), run by the developer, a pure API client of the service through its own server. Two menus: **Dashboard** (everything the service is configured with and has running, and new tagged versions of definitions) and **Testing** (a simulation of a real client with a live tree of how the flow runs).

## Rules of the epic

- Every internal route is off by default and exists only with its own variable and the bearer token (404 when off). The deployment files never set a switch. No log line, metric or span holds the user's words, a tool argument or answer, a token or an `inputs` value; the trace has its own store and event channel.
- The public routes and the answer a client receives do not change; the golden file `tests/session_runtime/golden/flow_golden.json` does not change.
- **No real model is run without asking the maintainer first** (T-13.15 asks). Never print, read out or copy `.env` values.
- The Python rules of `CLAUDE.md` (readable explicit code, one class per file, the three usage comments, `call_layout`) apply to every Python task; the rules of the standard (Go file shape, one type per file, guards) to every `web_ui/` task. Before writing Next.js code, read the docs in `web_ui/node_modules/next/dist/docs/`.
- If `web_ui/` passes the estimate (about 350 files and 8,000 to 10,000 lines) the work goes on and the report says so (Q15-34 B).

## Order and size

Sizes: S = under half a day, M = about a day, L = more than a day. T-13.2 to T-13.7 are the service, T-13.8 to T-13.13 the web project, T-13.14 and T-13.15 close the epic. T-13.8 can start in parallel with the service tasks.

| Order | Task | Name | Kind | State | Depends on | Size |
|---|---|---|---|---|---|---|
| 1 | [T-13.1](T-13.1_decisions.md) | Decisions | decision | done (2026-11-30) | — | S |
| 2 | [T-13.2](T-13.2_service-switches.md) | The switches of the service | code | todo | T-13.1 | M |
| 3 | [T-13.3](T-13.3_trace-model-and-store.md) | The trace: events, port and store | code | todo | T-13.2 | M |
| 4 | [T-13.4](T-13.4_trace-emission.md) | Emission in the runner | code | todo | T-13.3 | L |
| 5 | [T-13.5](T-13.5_trace-routes.md) | The trace routes | code | todo | T-13.3 | M |
| 6 | [T-13.6](T-13.6_dashboard-views.md) | The dashboard views of the service | code | todo | T-13.2 | L |
| 7 | [T-13.7](T-13.7_admin-versions.md) | Admin routes: create-only and dependents | code | todo | T-13.2 | M |
| 8 | [T-13.8](T-13.8_web-scaffold.md) | `web_ui/`: the project and its guards | code | todo | T-13.1 | M |
| 9 | [T-13.9](T-13.9_web-domain-and-application.md) | `web_ui/`: domain and application | code | todo | T-13.8 | L |
| 10 | [T-13.10](T-13.10_web-contracts-and-bff.md) | `web_ui/`: contracts, handlers, clients and composition roots | code | todo | T-13.9, T-13.5, T-13.6, T-13.7 | L |
| 11 | [T-13.11](T-13.11_dashboard-screens.md) | `web_ui/`: the Dashboard screens | code | todo | T-13.10 | M |
| 12 | [T-13.12](T-13.12_testing-screens.md) | `web_ui/`: the Testing screens | code | todo | T-13.10, T-13.4 | L |
| 13 | [T-13.13](T-13.13_definition-forms.md) | `web_ui/`: new tagged versions of definitions | code | todo | T-13.10, T-13.7 | L |
| 14 | [T-13.14](T-13.14_deployment-and-documents.md) | Deployment files, scripts, CI and documents | docs | todo | T-13.11, T-13.12, T-13.13 | M |
| 15 | [T-13.15](T-13.15_verification.md) | Verification | test | todo | T-13.14 | M |

## Exit criteria

Every task is done; the Python suite and `npm run check` are green; the golden file is unchanged; with every switch unset no internal route exists and no recorder runs; with the switches set both menus work as T-13.15 describes; the documents of the table of `CLAUDE.md` are true; the report of T-13.15 says what was and was not checked.
