# Q15 — `web_ui`: a developer web project to see the configuration and follow every message live

**Asked on 2026-11-30, answered by the maintainer the same day (1 to 37 on the page, 38 to 43 in a follow-up the same day) and processed the same day** into [T-13.1](../../tasks/T-13_web-ui/T-13.1_decisions.md) (*Resolution*) and [ADR-023](../../decisions/ADR-023-web-ui.md); PR-007 was approved and epic [T-13](../../tasks/T-13_web-ui/T-13_web-ui.md) created. Answers that were not the default: 8 B, 24 (the port is an environment variable: `WEB_UI_HOST` and `WEB_UI_PORT`, 41), 26 B, 27 B (no mock profile; the final check then uses real models after asking, 43), 30 B (the edit is a new tagged version, 38 to 42), 31 B, 34 B. Everything else took the default. [PR-007](../../proposals/PR-007-web-ui.md) was updated the same day.

Same format as Q01 to Q14: write your answer after `A:`; mark an option with `[x]`; `UNKNOWN`, `NOT APPLICABLE` and `LATER` are valid; **never write secrets**, tokens, real hosts or real customer data. Each question says why it matters and has my **default**, which I use if you write `Default` or leave it empty. Nothing is built until every question has an answer.

Previous questionnaire: [Q14](Q14_three-module-layout.md). The plan is [PR-007](../../proposals/PR-007-web-ui.md) (second version: a Next.js project with the structure of the other web projects, reached through its own server); the questions are numbered 1 to 43 and PR-007 names them as `Q15-<n>`.

---

## A. The switches of the service

1. **Names of the environment variables of the service.**
   - [ ] A: `AI_AGENT_INTERNAL_ADMIN`, `AI_AGENT_INTERNAL_DOCS`, `AI_AGENT_INTERNAL_DASHBOARD`, `AI_AGENT_INTERNAL_TRACES` (value `1`), plus `AI_AGENT_TRACE_MAX_MESSAGES` and `AI_AGENT_TRACE_MAX_BYTES`
   - [ ] B: one variable `AI_AGENT_INTERNAL=admin,docs,dashboard,traces` (a list)
   - [ ] C: other names: ______
   Why it matters: the names go into `.env.example`, `.env.github`, the workflow and the documents; renaming later touches all of them. There is no switch for the page: the service does not serve it.
   *Default: A.*
   A:Default

2. **May `/admin` and `/docs` change?** Today `/admin/*` exists when `AI_AGENT_ADMIN_TOKEN` is set, and `/docs`, `/redoc` and `/openapi.json` always exist with no token. Under the new rule both are internal.
   - [ ] A: yes to both: `/admin` needs its switch **and** the token; `/docs` needs its switch; announced in `deployment.md`
   - [ ] B: only `/admin` (leave `/docs` public)
   - [ ] C: neither (leave them as they are; the new routes only)
   Why it matters: A changes what any current deployment serves (Swagger disappears unless the switch is set).
   *Default: A.*
   A:Default

3. **May the internal routes be on in a deployed K3s environment?**
   - [ ] A: never in production; in a deployed development environment only through a separate repository Variable set by hand for that environment; the workflow never lists the switches for production
   - [ ] B: never in any deployed environment; local only
   - [ ] C: allowed in both, protected by the token
   Why it matters: traces hold the user's words and customer data (Dynamics). B is the safest; A lets you debug a shared development server.
   *Default: A.*
   A:Default

4. **Does the service refuse to start in production with a switch on?**
   - [ ] A: yes, `APP_ENV=production` plus any switch on is a `StartupError`, in addition to the one WARNING line whenever a switch is on
   - [ ] B: only the WARNING line
   Why it matters: A fails closed if someone sets a variable by mistake.
   *Default: A.*
   A:Default

5. **A group is on but `AI_AGENT_ADMIN_TOKEN` is empty.**
   - [ ] A: that group is **not enabled** and one WARNING says so
   - [ ] B: the service refuses to start
   - [ ] C: the group runs with no token (local address only)
   Why it matters: the routes must never be open to anyone who can reach the port.
   *Default: A.*
   A:Default

## B. The trace store and the live events

6. **Where the traces are kept and for how long.**
   - [ ] A: memory only, the last 50 messages, at most 2 MB each (a longer value is cut and marked), lost on restart
   - [ ] B: A plus an optional JSON-lines file (`AI_AGENT_TRACE_FILE`)
   - [ ] C: other limits: ______
   Why it matters: a file writes the user's words and customer data to disk; memory is cleared by restarting.
   *Default: A.*
   A:Default

7. **When are traces recorded?**
   - [ ] A: whenever the traces switch is on, even if the page is closed (a message sent by a script can be read afterwards)
   - [ ] B: only while a page has the stream open
   Why it matters: B records nothing for a message that began before the page connected, so an old message has no tree.
   *Default: A.*
   A:Default

8. **A route to delete traces.**
   - [ ] A: no; restarting the service clears them
   - [ ] B: `DELETE /internal/traces` and `DELETE /internal/traces/{id}` (token needed)
   *Default: A.*
   A:B

9. **How the live events reach the page.**
   - [ ] A: server-sent events from the service to the web server, passed through to the browser and read with `EventSource` on the page's own origin; replay with `after=<seq>`; a polling route as fallback
   - [ ] B: polling only, every 500 ms (less code, not "as it happens")
   - [ ] C: WebSocket
   Why it matters: A is real time with little code and needs no token in the browser (the web server holds it); C needs another library and another kind of route in both projects.
   *Default: A.*
   A:Default

10. **How the page links its message to its events.**
    - [ ] A: the page generates a UUID (through the id port) and sends it as `request_id` in the body (an existing field the service already uses as the trace id); the stream is opened before the message is sent
    - [ ] B: a new header `X-Trace-Id` that the public route would read
    - [ ] C: the session id plus a message number
    Why it matters: A and C leave the public route as it is; C breaks if two messages overlap.
    *Default: A.*
    A:Default

11. **A repeated `request_id`.**
    - [ ] A: a repeated id starts a new run with a suffix (`<id>.2`); the page always sends a fresh UUID anyway
    - [ ] B: refuse it on the trace routes only (the message still runs)
    *Default: A.*
    A:Default

## C. Access: the web project and the service

12. **Where the admin token lives.**
    - [ ] A: in the web project's **server** environment (`AI_AGENT_ADMIN_TOKEN` in its `.env`), never in the browser, never in the bundle, never logged
    - [ ] B: typed in the page and kept in `sessionStorage`, forwarded by the web server on each call
    - [ ] C: typed on every use
    Why it matters: A is the pattern of the other web projects and the browser never sees it; B and C let one web server be used against several agents but put the token in the browser.
    *Default: A.*
    A:Default

13. **Does the browser call the service directly or through the web project's server?**
    - [ ] A: through the web project's own server (a backend-for-frontend); the service needs no CORS and no change for the page's sake
    - [ ] B: directly from the browser to the service (the service would need CORS and the token would have to be in the browser)
    Why it matters: B contradicts question 12 A and opens CORS on a service that holds customer data.
    *Default: A.*
    A:Default

14. **May the web project point at an agent that is not on this machine?**
    - [ ] A: no by default: `AI_AGENT_BASE_URL` must be a local address; `WEB_UI_ALLOW_REMOTE_AGENT=1` allows another (for a shared development server, see question 3)
    - [ ] B: any URL
    Why it matters: a mistake in `.env` must not point a debugging tool at production.
    *Default: A.*
    A:Default

15. **Where the web project may run.**
    - [ ] A: developer machines only: no Dockerfile, no deploy workflow, no K3s file, listens on `127.0.0.1`, and answers 404 to everything when `NODE_ENV=production` unless `WEB_UI_ALLOW_PRODUCTION=1`
    - [ ] B: A without the production guard
    - [ ] C: it may be deployed to a development environment (needs its own deployment files and a login)
    *Default: A.*
    A:Default

## D. The web project: stack, structure and process

16. **Stack.**
    - [ ] A: the stack of the other web projects: Next.js 16 (App Router), React 19, TypeScript strict, Tailwind 3 with shadcn/ui over Radix (only the components used), zod, Vitest and Testing Library, dependency-cruiser, ESLint, npm
    - [ ] B: A with another package manager: ______
    - [ ] C: another framework: ______ (this breaks "same structure and framework")
    *Default: A.*
    A:Default

17. **How much of the structure.**
    - [ ] A: the full structure (domain, application with ports and screen services, contracts, `infrastructure/inbound|outbound`, two composition roots, the guard tests), limited to **two areas** (`testing` with the trace, and `dashboard`); about 300 small files
    - [ ] B: the full structure with the compile and boundary guards, but the domain and application of the dashboard collapsed into one service per area (about 200 files)
    - [ ] C: the same folders without the guard tests and the compile check (not recommended: the rules would not be enforced)
    Why it matters: the structure is a requirement; A and B differ in how many files a developer tool needs.
    *Default: A.*
    A:Default

18. **Language of the screens.**
    - [ ] A: English (the service, its documents and its fields are in English)
    - [ ] B: Spanish, like the other web projects
    Why it matters: the wording lives in `messages` files per area, so changing it later is cheap, but the tests assert the texts.
    *Default: A.*
    A:Default

19. **Dashboard use cases.**
    - [ ] A: one generic `ReadView` use case over a closed list of view names (sessions, profiles, flows, steps, models, prompts, schemas, mcp, configuration, usage), plus `PreviewPrompt`; one column definition per view in the UI
    - [ ] B: one use case, port and service per view (the strict reading of the standard; about 60 more files)
    *Default: A.*
    A:Default

20. **Customer data in traces.**
    - [ ] A: no masking in the store; a "mask" checkbox in the page that hides values in the display only; always redacted: `token`, `Authorization`, any key named like `api_key`, `secret` or `password`, environment values, MCP URLs
    - [ ] B: mask known customer fields (names, addresses, tax ids) in the store
    - [ ] C: do not record tool answers at all (name, outcome and duration only)
    Why it matters: B and C lose what you need to debug a wrong answer; A keeps it, protected by switches, token, local use and bounds.
    *Default: A.*
    A:Default

21. **Continuous integration for `web_ui/`.**
    - [ ] A: a workflow that runs only when `web_ui/**` changes and runs `npm run check` (lint, typecheck, core compile, boundaries, tests); no deploy, no secret
    - [ ] B: no CI; you run `npm run check` by hand
    Why it matters: A needs Node on the runner and one more workflow file in this repository.
    *Default: A.*
    A:Default

22. **Where the documents of the web project live.**
    - [ ] A: inside `web_ui/docs/` in the same layout as the other web projects (architecture, api, configuration, security, development, decisions); this repository's documents link to them and `check_docs.py` skips that folder
    - [ ] B: in this repository's `docs/` under `docs/web_ui/`
    Why it matters: B puts TypeScript paths under the Python path checker.
    *Default: A.*
    A:Default

23. **Keeping the web project's contracts in step with the service.**
    - [ ] A: one zod schema per route, a conformance test of each against a recorded real answer of the service, and an optional `npm run contracts:check` that compares the schemas with the service's `/openapi.json` (needs the docs switch)
    - [ ] B: recorded answers only
    *Default: A.*
    A:Default

24. **Port and run command.**
    - [ ] A: `npm run dev` on port 9003 (the other web project uses 9002), `-H 127.0.0.1`
    - [ ] B: another port: ______
    *Default: A.*
    A:Default, but set on env vars, like the ai agent port

25. **Look.**
    - [ ] A: the shadcn theme with the neutral palette and the system font stack, light and dark by the browser setting, no brand images
    - [ ] B: reuse the company brand assets and the fonts of the other web projects
    *Default: A.*
    A:Default

## E. The Testing menu

26. **May Testing call real models?**
    - [ ] A: by default only profiles on a mock model set; a real profile needs a checkbox "this costs money" and shows the estimate of `check_agent --explain`; I never run real models myself without your word
    - [ ] B: all profiles are equal; the page only shows a warning
    - [ ] C: mock profiles only, real profiles are not selectable
    Why it matters: every message on a real profile costs money (and Google's free tier has a daily cap).
    *Default: A.*
    A:B

27. **A mock profile for development.**
    - [ ] A: add one `mock` profile and a scripted model set that the service can load when the traces switch is on, so Testing can be tried at no cost
    - [ ] B: do not add it; Testing in development uses real models
    - [ ] C: add it to the tests only, not to `resources/`
    Why it matters: without it nothing in Testing is free. It changes `resources/` and I must verify that the golden file does not move.
    *Default: A.*
    A:B

28. **Which profiles and which request fields.**
    - [ ] A: every enabled profile of the dashboard; all four optional fields (`token`, `inputs`, `return`, `pause_id`) plus `speak_movements` and `client`; `token` is typed, never saved by the page or the web server and never stored in the trace
    - [ ] B: only `default`, `identification` and `chat`; no `token`
    - [ ] C: other: ______
    *Default: A.*
    A:Default

29. **"Send again".**
    - [ ] A: same body, new `request_id`, same session
    - [ ] B: A, and also "in a new session"
    Why it matters: repeating in the same session changes the history the steps see.
    *Default: A.*
    A:Default

## F. The Dashboard

30. **Read-only or may it edit definitions?**
    - [ ] A: read-only in v1; the `/admin` routes stay for scripts
    - [ ] B: edit and reload from the page (needs the admin switch, a diff view and error display)
    *Default: A.*
    A:B

31. **What the dashboard shows of the MCP servers.**
    - [ ] A: server name, `allowed_tools`, `job_protocol`, tools per profile and step; never a URL
    - [ ] B: also the host name, without path or query
    Why it matters: the Dynamics URL is a secret per environment.
    *Default: A.*
    A:B

32. **Sessions in the dashboard.**
    - [ ] A: add `started_at` (through the clock port) and a `SessionActivity` counter that exists only when the dashboard switch is on; the `Session` domain object does not change
    - [ ] B: show only what the registry has now (id, user, name, waiting), with no counts or tokens
    *Default: A.*
    A:Default

## G. How we work

33. **Order of the build.**
    - [ ] A: service switches, trace store, emission, trace routes and dashboard routes first (T-13.2 to T-13.6), with the web scaffold in parallel (T-13.7), then the web domain and application, the web server and clients, the Dashboard screens, the Testing screens, and last documents and verification
    - [ ] B: web scaffold and Dashboard first (visible sooner), traces after
    Why it matters: B gives something to look at early; the live view, the hardest part, would come last.
    *Default: A.*
    A:Default

34. **If the web project grows past the estimate** (300 files, 8,000 lines).
    - [ ] A: I stop, tell you the number and the reason, and you decide
    - [ ] B: keep going, report at the end
    *Default: A.*
    A:B

35. **The final check.**
    - [ ] A: I start the service and the web project on the mock profile with all switches on (both menus, a message that succeeds and one that stops, the live tree) and again with every switch off (no internal route; the page says unavailable), and I list what I checked and what I did not
    - [ ] B: tests only; you start it
    *Default: A.*
    A:Default

36. **Commits during the epic.**
    - [ ] A: nothing is committed until you ask; the work stays on `feature_ui_web`
    - [ ] B: one commit per task, no push
    *Default: A.*
    A:Default

37. **Anything else about the page** that the proposal does not show well: ______
    A:

## H. Follow-up asked after the answers (2026-11-30)

Your answers 8 B, 24, 26 B, 27 B and 30 B left these open. Each was answered with the question tool the same day and is written here as it was chosen.

38. **What happens to the definitions that point at the original when a tagged version is saved?** (30 B: an edit creates `<name>_v1.0` and never overwrites; a flow still lists the old step and a profile still names the old flow.)
    - [ ] A: a standalone copy only; you create the flow or profile that should use it, each as its own tagged version
    - [ ] B: a checkbox "also create tagged copies of what uses it" creates the whole chain (`step_v1.0`, `flow_v1.0`, `profile_v1.0`) pointing at each other, so the new profile runs at once
    - [ ] C: always the chain
    Why it matters: A changes nothing behind your back but a new step is not used by anything; C creates files you may not want.
    *Default: A.*
    A:B (offer the chain)

39. **How the tag is typed and checked.**
    - [ ] A: `v<major>.<minor>`, typed by you, required; the page proposes the next free one; if `<name>_v1.0` exists the save is refused (409) by the service, which never overwrites
    - [ ] B: free text (letters, digits, dot, dash, underscore), same refusal
    *Default: A.*
    A:A
    *Changed 2026-11-30 (T-13.7): a definition name allows no dot, so the tag is written `v1-0` in the name (`special_v1-0`); the maintainer chose it.*

40. **May the page remove definitions?**
    - [ ] A: only tagged versions made here; an original can never be removed from the page; the service still refuses a removal something uses
    - [ ] B: no removal at all
    - [ ] C: any definition
    *Default: A.*
    A:A

41. **The variables of the port of the web project** (24: set on environment variables, like `HTTP_ADDR` of the AI Agent).
    - [ ] A: `WEB_UI_HTTP_ADDR=127.0.0.1:9003`, same format as `HTTP_ADDR`
    - [ ] B: `WEB_UI_HOST` and `WEB_UI_PORT`
    - [ ] C: `PORT` only
    *Default: A.*
    A:B (`WEB_UI_HOST`, default `127.0.0.1`, and `WEB_UI_PORT`, default `9003`)

42. **`state_fields` and `price_list`.** They are single catalogs the service loads by a fixed name, so a tagged copy would never be used by anything.
    - [ ] A: read-only in the page; forms exist for the six kinds that can have tagged copies (profile, flow, step, model_set, mcp_server, prompt)
    - [ ] B: editable as a tagged copy, inert until you point the loader at it by hand
    - [ ] C: the one exception to "never overwrite", with a confirm dialog and the old content as a diff
    *Default: A.*
    A:A

43. **The final check of the page with no mock profile** (27 B and 35 A said "on the mock profile").
    - [ ] A: a test-only script starts the service with scripted models (costs nothing)
    - [ ] B: real models, and I ask you first: the profile, 1 or 2 messages and the budget are stated before the run
    - [ ] C: tests only; you start it
    *Default: A.*
    A:B (real models, ask first)
