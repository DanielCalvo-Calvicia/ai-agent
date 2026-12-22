# web_ui

An optional developer page for the AI Agent service: a **Dashboard** to see how the service is configured and a **Testing** page to talk to a profile and follow every message through its steps. It runs only on a developer machine, listens on a local address and is **not** served by the Python service ([PR-007](../docs/proposals/PR-007-web-ui.md), [ADR-023](../docs/decisions/ADR-023-web-ui.md), epic [T-13](../docs/tasks/T-13_web-ui/T-13_web-ui.md)).

**State (T-13.10):** the project, its guards, the shell with the two empty menus, the framework-free core (the trace tree, the use cases and the screen services), and the wire: the zod contracts, the sixteen routes of this project's server (`docs/api`), the gateways to the service, the browser clients with the live stream, and the two composition roots, all tested against recordings of the service's real answers. The Dashboard screens are built (T-13.11: ten tabs, one table per view, the prompt preview); the Testing screens are built too (T-13.12: the client, each message with its request, response and time, and the live and finished flow tree); the Definitions tab of the Dashboard is built too (T-13.13: a structured form per kind that makes a new tagged version, never overwriting one).

**Resource packs (T-15.9, [ADR-025](../docs/decisions/ADR-025-resource-packs.md)):** a profile is named `<pack>-<profile>` everywhere. The Testing page always sends a profile (it starts on `default-default` and offers the public names; with none the server answers `ProfileRequired`). The Dashboard tables of profiles, flows and steps have a `pack` column and a pack filter; `models`, `prompts` and `schemas` show one group of tables per pack. The Definitions tab has a pack select next to the kind and addresses `/api/v1/definitions/{pack}/{kind}/...`; a tagged copy and its chain stay in the pack, and the copy of a profile is `<name>_v1_0` (a profile name allows no `-`). The recorded answers in `tests/contracts/recorded/` are made again by `python web_ui/scripts/record_agent_answers.py` (scripted models, a temporary copy of `packs/`).

## Run

```powershell
copy .env.example .env      # then fill AI_AGENT_ADMIN_TOKEN for the Dashboard
npm install
npm run dev                 # http://127.0.0.1:9003 (WEB_UI_HOST, WEB_UI_PORT)
npm run check               # lint, typecheck, core compile, import boundaries, tests
```

The service must run with its internal switches on (`AI_AGENT_INTERNAL_DASHBOARD=1`, `AI_AGENT_INTERNAL_TRACES=1`, `AI_AGENT_INTERNAL_ADMIN=1` and `AI_AGENT_ADMIN_TOKEN`), never in production.

## Rules

- A pure API client: the browser talks only to this project's own server, which holds the admin token and calls the service.
- Local only: `WEB_UI_HOST` must be a local address; with `NODE_ENV=production` every route answers 404 unless `WEB_UI_ALLOW_PRODUCTION=1`; no Dockerfile, no deploy workflow, no Kubernetes file.
- Four tiers (`src/domain`, `src/application`, `src/infrastructure`, `src/composition-root`) with one-way imports enforced by `npm run check`; `src/application` and `src/domain` compile without DOM or Node typings.
- Read `node_modules/next/dist/docs/` before writing Next.js code (see `AGENTS.md`).

Documents: [docs/](docs/README.md).
