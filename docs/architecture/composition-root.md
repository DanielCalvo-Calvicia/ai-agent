# The composition root

**Written 2026-11-26 (epic T-12, [ADR-022](../decisions/ADR-022-three-modules.md)).** It is the only place that knows all three modules ([engine](engine.md), [session runtime](session-runtime.md), [client connection](client-connection.md)). It has the layout of `dynamics_microservice/internal/composition_root`. The `main.py` at the root of the project is only the entry point (`python main.py`); the real main is `composition_root/main.py`.

## Folders

| Folder | What it holds |
|---|---|
| `main.py` | `app`, `run()` (`composition_root.main:app`), `HTTP_ADDR`, `AI_AGENT_RELOAD` |
| `config/project_paths.py` | `ProjectPaths`: the root, `resources_root`, the `.env` that never overrides the environment; nothing changes the working directory |
| `startup/` | `StartupError`, `StartupReport` (what was loaded, what was disabled, by file and count; **the service does not start when `default` cannot run**) |
| `containers/engine/` | `platform_container` (settings, files, config source, clock, ids, random, prices), `capabilities_container` (model, usage), `configuration_container` (`assemble_configuration`, `configuration_service`, `config_watcher`), `mcp_adapters` (built after the assembly, with the servers that can be reached), `session_runtime_link_container` (the engine's doors for the runtime) |
| `containers/session_runtime/` | `known_names_container` (the code steps and functions the runtime can run, given to the assembly), `engine_link_container` (the runtime's outbound adapters over the engine's doors), `services_container` (`session_service`: selector, runner, message service), `client_link_container` (the runtime's doors for the client), `admin_container` (`configuration_admin`) |
| `containers/client_connection/` | `http_container` (`http_app`: routes, tracing middleware, admin routes when a token is set), `session_runtime_link_container` (the client's ports over the runtime's doors) |
| `dependencies/<module>/` | one plain function per thing built; a test can call each one |
| `containers/service_container.py` | `create_app(root, platform, capabilities)` |

## Order of `create_app`

1. `PlatformContainer` and `CapabilitiesContainer` (the engine's own adapters; a test gives a fake for every port).
2. `known_names()` and `assemble_configuration`: every profile, flow, step, model set and MCP server is loaded and checked. A profile with a problem is disabled and logged; `default` unusable is a `StartupError`.
3. `configuration_service`: the catalog holds the first snapshot (version 1).
4. `ContextToolActivity` (runtime) is given to the engine's MCP adapter: it is the one call that goes up, and it is an argument, never an import.
5. The engine's doors (`session_runtime_link`) and the runtime's `session_service` over the `engine_link`.
6. The client's `http_app` over the runtime's `client_link`. With `AI_AGENT_INTERNAL_ADMIN=1` and `AI_AGENT_ADMIN_TOKEN` set, the admin port and routes are built too; `/docs`, `/redoc` and `/openapi.json` exist only with `AI_AGENT_INTERNAL_DOCS=1`.

With `AI_AGENT_INTERNAL_TRACES=1` (and the token) `trace_container` builds the trace store, the redaction and the reader and the client doors get the reader; with it off nothing is built (T-13.3).

Before step 1, `create_app` reads the internal switches (`startup/internal_switches.py`, `InternalSwitches`, ADR-023, T-13.2): a group that holds data is enabled only when its `AI_AGENT_INTERNAL_*` variable is `1` and the admin token is set; with `APP_ENV=production` and any switch on the service **does not start** (`StartupError`); one WARNING names the switches that are on (names only).
7. With `AI_AGENT_WATCH_CONFIG=1`, the `ConfigWatchHandler` starts and stops with the application (every 5 s it compares the fingerprint of the packs (the folders of `packs/` and the installed packages) and reloads on a change).

## Rules

- Nothing in a module imports `composition_root`.
- A new thing built is one function in `dependencies/<module>/` and, when it needs other parts, a line in the container.
- The container order above is the dependency order; a part that needs the assembly is built after it (`McpAdapters`).
