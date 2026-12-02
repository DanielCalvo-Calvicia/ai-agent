# Configuration

See `../../.env.example`. Server only, read in `src/composition-root/server/config/env.server.ts`: `AI_AGENT_BASE_URL` (a bare local http(s) origin unless `WEB_UI_ALLOW_REMOTE_AGENT=1`), `AI_AGENT_ADMIN_TOKEN` (never `NEXT_PUBLIC_`, never echoed), `WEB_UI_ALLOW_PRODUCTION`. Read by `scripts/launch-settings.mjs`: `WEB_UI_HOST` (default `127.0.0.1`, must be local) and `WEB_UI_PORT` (default `9003`).
