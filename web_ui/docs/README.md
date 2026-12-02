# web_ui documents

Skeleton written in T-13.8; each folder is filled by the task that builds what it describes (T-13.14 closes them).

| Folder | Will hold |
|---|---|
| [architecture/](architecture/README.md) | the four tiers, the folders, the import rules and their guards |
| [api/](api/README.md) | the routes of this project's own server (`/api/v1/...`) |
| [configuration/](configuration/README.md) | `WEB_UI_HOST`, `WEB_UI_PORT`, `AI_AGENT_BASE_URL`, `AI_AGENT_ADMIN_TOKEN`, `WEB_UI_ALLOW_REMOTE_AGENT`, `WEB_UI_ALLOW_PRODUCTION` |
| [security/](security/README.md) | local only, the token stays on the server, the 404 in production |
| [development/](development/README.md) | how to run and test |
| [decisions/](decisions/README.md) | decisions of this project (the main one is ADR-023 of the service) |
| [tasks/](tasks/README.md) | the tasks of epic T-13 |
