# ADR-021 — The application layer, infrastructure and composition root are written again from the layout of T-10

**Status:** Accepted (2026-11-18, by the maintainer in [Q13](../setup/questionnaires/Q13_application-layer.md)). **Planned, not built:** epic [T-10](../tasks/T-10_application-layer/T-10_application-layer.md); the tree is [application-layout.md](../tasks/T-10_application-layer/application-layout.md). Nothing runs until T-10.14.

## Decision

1. The tree, the nine layers and the table of allowed imports of `application-layout.md` sections 2 and 3 (14 packages, 118 files), with guard tests (layers, shape, ports, purity, logging) and `tests/test_clean_architecture.py`.
2. Decided by me and accepted without a question (layout section 1, D1-D14): sync code; ports for files, variables, clock, ids and randomness; no module singletons and no step registry; `ToolActivityPort`; the tools of a call passed to `ask`; one `Request` builder; no `TextRequestDTO`; correlation id read by the HTTP adapter; no `os.chdir`; **`infrastructure` still never imports `domain`**.
3. What the service does with what the stricter domain refuses (Q13):
   - **A model answer:** retried on the same model up to `AI_AGENT_MAX_ATTEMPTS`, then an apology; no fallback model (the fallback stays for a lack of capacity, ADR-014).
   - **A file at start:** only what uses it is disabled and logged; **the service does not start when `default` is unusable**.
   - **A request field** (blank message or username, bad email, blank session id): new `error_code` `INVALID_REQUEST`, success false, an apology; the models are not called. `api.md` and `requirements.md` change in T-10.17.
   - **A tool the domain refuses:** that tool is skipped and logged (server name and a count, never text).
4. **What the models are told** is the JSON of `to_dict()`, not the Python `repr` of the classes. The golden file changes on purpose.
5. **`settings` and `initial_state` of a profile are applied** (the profile's number wins over the variable).
6. `scripts/describe_layers.py` writes the tree of `domain.md` and `application.md`; a test fails on drift.
7. **How we work:** no real call to a model until the maintainer asks (T-10.18 waits for that); `old/` is kept until all the checks pass and then deleted (T-10.19); the work stays on `feature_full_reorganitzation`, **no pull and no push**.

## Consequences

The service is stricter than `old/` in the cases above and answers `INVALID_REQUEST` where it ran a blank message. R1 to R6 (requests to the domain) are decided in T-10.1 follow-up. Dated notes are added here when each task is done.

## Note 2026-11-19: what was built (epic T-10)

The decisions D1 to D14 and the answers of Q13 were built as written (the Notes of each task `T-10.1` to `T-10.19` list every difference and every rule that is stricter than the old code). In short:

- `application/` has nine layers (`application.md`), 120 modules, and the guard tests of `tests/application/` keep them; `infrastructure/` and `composition_root/` follow the rule that `infrastructure/` never imports `domain/`.
- **Differences from the plan worth knowing**: the Claude schema check and its port were dropped (dead code, T-10.9); `load_mcp_servers` returns ALL servers and the MCP adapter decides which it can reach (`ReachableServers`, T-10.13); `composition_root` has an extra `McpAdapters` (the MCP side needs the assembly first, T-10.14); the scripts are a package with `scripts/tables/` (T-10.15); `scripts/check_docs.py` and `scripts/describe_layers.py` keep the documents true (T-10.15, T-10.17).
- **Behaviour that changed on purpose**: the `error_code` of a failed step is its kind; `INVALID_REQUEST`; the model's input text is JSON; profile `settings` and `initial_state` are applied; a refused model answer never goes to the fallback models; a tool the domain refuses is skipped; the service does not start without `default`.
- **Behaviour that differs and is the maintainer's call (T-10.16)**: the history of a request that asked a question now holds the question as the reply; the old history left it out.
- **Verified**: 3,500 tests with scripted models; the golden file of 21 scenarios differs from the old one only in the wording of the messages and the tools of the operator; the service started with no provider keys and answered `/health` and `/available`. **Not verified**: any real model call or real MCP server (T-10.18).
