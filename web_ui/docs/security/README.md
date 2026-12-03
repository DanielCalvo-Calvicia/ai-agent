# Security

- Listens on a local address only; a non-local `WEB_UI_HOST` stops the launcher.
- With `NODE_ENV=production` every route (pages and `/api`) answers 404 unless `WEB_UI_ALLOW_PRODUCTION=1` (`src/proxy.ts`).
- **The profile token (2026-12-02):** the Testing menu chooses a profile from a dropdown (read from the Dashboard's `profiles` view) and fills in the `token` its file holds, a development token that only checks that the profile asked is the profile that runs (the service refuses a profile whose `token` does not match its `token_sha256`). The page shows it in the token field and in the Dashboard's profile detail, sends it only in the body of the message, and shows it in no request, answer or log line of a message. Without the Dashboard switch the dropdown becomes a text field and the token is typed.
- The admin token is a server variable; the build output holds no token variable name (checked in T-13.8).
- The admin token is read once by `env.server.ts` and used only by the gateways of the internal routes (`FetchTraceGateway`, `FetchDashboardGateway`, `FetchDefinitionsGateway`, the stream relay); the public routes of the service are called with no token. Tests prove it is in no answer, no header and no log line, and that a gateway does not call at all without it.
- Every `POST` and `DELETE` checks its origin and takes only strict JSON of at most 64 KB; every `/api` answer is `no-store` and an error is a code, never a message of the service.
- A definition is only ever created (`If-None-Match: *`): the service refuses a name that exists, so an original cannot be overwritten from here; removal is refused in the use case unless the name ends in `_v<major>-<minor>`, and the page offers it only for such a name, after a confirmation. The service writes the new file under `resources/` of its working tree: nothing is committed by the page.
- Pages carry a nonce Content-Security-Policy; `/api` answers `default-src 'none'`; no HSTS (plain http on 127.0.0.1).
