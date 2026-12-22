# Tasks

Hierarchical task plan, same format as `dynamics_microservice/docs/tasks`. Epics so far: **T-01 use the `dynamics_microservice` MCP tools from ai-agent** (done: T-01.9, the first real run, on 2026-10-29) and **T-03 Claude as a provider** (done on 2026-10-30; `docs/decisions/ADR-013-claude-through-sanitized-structured-outputs.md`) and **T-02 refresh the model catalog: no GitHub Models, Google free tier by default** (done on 2026-10-30; created 2026-10-27, plan in `docs/proposals/PR-004-model-catalog-gemini-free-tier.md`). **T-08 a fast tool path as a common module, profiles choose its MCP servers and steps** was planned on 2026-11-11 (`docs/decisions/ADR-019-fast-tool-path.md`, proposed; nothing built). **T-07 the follow-up of an MCP job is code, chosen per server** was planned on 2026-11-11 (`docs/decisions/ADR-018-mcp-job-follow-up-per-server.md`, accepted the same day; nothing built). Two epics were added on 2026-11-02: **T-05 structure: profiles, flows and steps as three pluggable layers** (plan in `docs/proposals/PR-005-flows-steps-profiles.md`, `docs/decisions/ADR-015-profiles-flows-steps.md`) and **T-06 redesign: the new flows, steps, prompts and profiles**, which starts after T-05 and after the maintainer's specification (T-06.1). **T-09 the domain layer as base objects** was planned on 2026-11-16 (`docs/decisions/ADR-020-domain-base-objects.md`, accepted; the code is in `old/` and the domain is written from scratch; branch `feature_full_reorganitzation`). It is written to be executed step by step: every leaf task states what to create or change, what it must not do and how to prove it is done.

The order, with the state and date of each task, is in [ORDER.md](ORDER.md). The board is in section 5. The prompts to start or resume the build in another session are in [PROMPTS.md](PROMPTS.md).

## 1. Structure and naming

- Every task is a Markdown file. A task with subtasks lives in a folder of the same name, and its own file has the same name inside that folder. Leaves are single files.
- IDs are hierarchical and stable: `T-01` -> `T-01.3`. Never reuse or renumber an ID.
- A parent describes goal, order and exit criteria; **leaves carry the implementation detail**.
- Every task file starts with a table: `Status`, `Kind`, `Parent`, `Depends on`, `Blocks`, `Size` (S, M, L), then *Goal*, *Files*, *Specification*, *Acceptance criteria*, *Verification* and, once started, *Notes*.

```text
docs/tasks/
├── README.md                                   (this file)
├── ORDER.md                                    the order, the state and the date of every task
├── T-01_dynamics-mcp/                          epic
│   ├── T-01_dynamics-mcp.md
│   └── T-01.1_decisions.md ... T-01.12_tool-call-metrics.md      leaves (T-01.10 to T-01.12 were added after Q03 and Q04)
├── T-02_model-catalog-refresh/                 epic
    ├── T-02_model-catalog-refresh.md
    └── T-02.1_decisions.md ... T-02.10_first-real-run.md         leaves
├── T-03_claude-provider/                       epic
│   ├── T-03_claude-provider.md
│   └── T-03.1_decisions.md ... T-03.7_prices-of-the-other-claude-ids.md leaves
├── T-04_llm-resilience/                        epic
│   ├── T-04_llm-resilience.md
│   └── T-04.1_decisions.md ... T-04.3_tests-and-documentation.md leaves
├── T-05_profiles-flows-steps/                  epic
│   ├── T-05_profiles-flows-steps.md
│   └── T-05.1_decisions.md ... T-05.18_documentation.md          leaves
├── T-06_redesign/                              epic
│   ├── T-06_redesign.md
│   └── T-06.1_specification.md ... T-06.8_runtime-folder-layout.md       leaves
├── T-07_mcp-job-follow-up/                     epic (planned 2026-11-11)
│   ├── T-07_mcp-job-follow-up.md
│   └── T-07.1_decisions.md ... T-07.11_recall-tools.md                  leaves
└── T-08_fast-tool-path/                        epic (planned 2026-11-11)
    ├── T-08_fast-tool-path.md
    └── T-08.1_decisions.md ... T-08.11_triage-profile.md                  leaves
├── T-09_domain-base-objects/                   epic (planned 2026-11-16)
    ├── T-09_domain-base-objects.md
    ├── domain-layout.md                        the agreed layout of domain/
    └── T-09.1_decisions.md ... T-09.13_fresh-start-preparation.md         leaves (T-09.10 cancelled)
└── T-10_application-layer/                     epic (planned 2026-11-18)
    ├── T-10_application-layer.md
    ├── application-layout.md                   the proposed tree of application/
    └── T-10.1_decisions.md ... T-10.20_domain-additions.md                 leaves
└── T-12_three-module-layout/                   epic (planned 2026-11-24)
    ├── T-12_three-module-layout.md
    ├── old-to-new.md                           the 339 files that move
    └── T-12.1_decisions.md ... T-12.24_verification.md                     leaves
└── T-13_web-ui/                                epic (planned 2026-11-30)
    ├── T-13_web-ui.md
    └── T-13.1_decisions.md ... T-13.15_verification.md                     leaves
└── T-14_agent-response/                        epic (planned 2026-12-02)
    ├── T-14_agent-response.md
    └── T-14.1_decisions.md ... T-14.8_verification.md                      leaves
└── T-15_resource-packs/                        epic (planned 2026-12-21)
    ├── T-15_resource-packs.md
    └── T-15.1_decisions.md ... T-15.15_packs-hold-only-what-they-use.md                     leaves
```

## 2. Execution protocol

1. Pick the first task whose status is `todo` and whose `Depends on` tasks are all `done`. A `decision` task that is `awaiting-user` **stops the chain**: ask the user, record the answer in its *Resolution*, then continue.
2. Read `CLAUDE.md`, `docs/architecture/architecture.md` and the documents the task names before touching code.
3. Create or modify only the files listed under *Files* (tests included). Another file, folder or dependency means updating the task first.
4. Implement, then run the task's *Verification* and the baseline of section 3. A task is `done` only when every acceptance criterion passes.
5. Set its `Status` (and its row in section 5 and in `ORDER.md`), update the parent if its exit criteria are met, and record any new fact or deviation in *Notes*.
6. Never edit generated files by hand (the schema tree, `docs/models/*`).
7. All work of epic T-01 goes on the one branch `feature_dynamics_mcp` (no branch per task, Q04-5). Do not commit, push or open a pull request unless the user asks. Do not run anything that calls a real LLM or the real service without asking: it costs money.

Status values: `todo`, `awaiting-user`, `blocked`, `in-progress`, `done`, `cancelled` (not going to be done; the file stays, the ID is never reused).

## 3. Baseline definition of done (every code task)

- `python -m pytest tests` passes (mock-based, no keys, no network). The `windows` venv must exist; if it does not, create it with **Python 3.14** (`py -3.14 -m venv windows`, then `pip install -r requirements.txt`) and **ask once more right before installing** (Q04-7). The folder is git-ignored.
- `python scripts/split_schemas.py` reports no drift of the schema tree.
- A change to a prompt, schema, model or message format changes `tests/golden/flow_golden.json`: read the diff first, then regenerate on purpose (`UPDATE_GOLDEN=1`).
- The layering tests stay green (`test_orchestration_layout.py`, `test_phase_structure.py`); `domain/` imports nothing of the application, `application/` never imports `infrastructure/`.
- Keep the LLM adapter behind `LLMOutboundPort`; every phase file keeps its constants at the top.
- Code reads like the surrounding code: same comment density, naming and idiom.
- No secret, token or real customer data in code, tests, fixtures, prompts or documents; `.env` values are never printed. **No log line, metric or span holds a tool argument or a tool answer** (Q02-7). Hosts, tenants, environments and companies of Business Central are placeholders only.
- The documents that describe the change are true again (the table in `CLAUDE.md`).
- The Go project (`dynamics_microservice`) is **read-only** for this plan: never modify it.

## 4. Facts the tasks rely on

Verified on 2026-10-27 against both projects.

| # | Fact |
|---|---|
| F1 | `dynamics_microservice` serves MCP at `POST /mcp` (`MCP_PATH`) on the same port as its REST API: **Streamable HTTP**, stateless, plain JSON answers, no event stream; `GET` and `DELETE` answer 405; no authentication (`docs/api/mcp.md`, ADR-025 of that project). |
| F2 | Its tools: workflows `customer_orders`, `order_status`, `customer_card`; `list_workflows`, `get_guidance`, `get_job_result`, `cancel_job`; and, only with `MCP_EXPOSE_GENERIC_TOOLS=true` (default), `list_tables`, `describe_table`, `plan_query`, `run_query`. All read-only. |
| F3 | Every tool that reaches Business Central takes optional `environment` and `company`; the server defaults them (`MCP_ENVIRONMENT`, `MCP_COMPANY`). |
| F4 | A call waits up to `MCP_JOB_WAIT` (20 s) for its query; when it is not done the answer is `status: running` with a `job_id` and `next_offset`, read with `get_job_result`. |
| F5 | Answers are a few metadata lines (`returned`, `total`, `coverage`, `hint`) and a table delimited with `\|`, capped at 500 rows and 65,536 bytes. A failed call is a tool error `error (<kind>): <message>` with kind `input`, `not_found`, `retry_later`, `source_problem` or `internal`. |
| F6 | ai-agent MCP client: `SUPPORTED_TYPES = ("sse",)` in `infrastructure/outbound/mcp/config.py`; `client_manager.py` opens every session with `sse_client`; `tool_catalog.py` skips any type other than `sse`; one session per call. |
| F7 | `SERVER_TIMEOUT_SECONDS = 10` in `tool_catalog.py`, used by listing and by `tool_executor.py`, covers the whole session (connect, initialize, call). *Changed by T-01.4 (2026-10-27): the constant is now `LIST_TIMEOUT_SECONDS`, and a call uses `call_timeout_seconds()` (default 30).* |
| F8 | `mcps/*.json` are expanded with `${NAME}` by `expand_env`; a variable that is not set stays as written. `mcps/aws_microservice.json` is SSE at `http://localhost:8080/mcp/sse`; `fetch` and `filesystem` are stdio (skipped). |
| F9 | `prompts/capabilities.txt` ends with "No external service is connected"; the triage prompt's CAPABILITY CHECK treats any external service as impossible. *Changed by T-01.5 (2026-10-27): it now lists reading Business Central data through tools and ends "No other external service is connected"; the CAPABILITY CHECK only refuses a service the capabilities do not list.* |
| F10 | `task_category.domain` picks the flow; `data` (like any value other than `communication` and `movement`) goes to the special flow, whose project manager plans `mcp_tool_call` actions from the tool list. Phase 5 runs one action (one LLM call), phase 6 cleans the result. |
| F11 | Langfuse, when its keys are set, stores the user's text, the prompts and the answers of every call. For this epic that is accepted on purpose, with a trusted project, so the maintainer can see the data in the prototype (Q01-5 B, Q02-6 A). |
| F12 | A session keeps, for each earlier exchange, the user message and the reply that was sent (`AI_AGENT_HISTORY_TURNS`, default 6); triage and the project manager read them. Tool answers are not stored (Q04-1 A). |
| F13 | The MCP tool retry loop is in `application/orchestration/flows/action_executor.py` (`for attempt in range(max_attempts())`); `AI_AGENT_MAX_ATTEMPTS` (3) is shared with LLM calls and `retry` answers. *Refined by T-01.4 (2026-10-27): the loop re-asks the whole phase-5 step, not only the tool; a tool that failed for good stops it (`mcp_ports.watch_tool_failures`), and the tool call itself is retried once inside `MCPToolExecutor`.* |
| F14 | GitHub Models was **retired on 2026-07-30** (playground, model catalog, inference API and bring-your-own-key); GitHub names Azure AI Foundry and GitHub Copilot as the replacements (docs.github.com/en/github-models, read 2026-10-27). Foundry is a paid Azure service that needs an Azure resource, a model deployment and its own endpoint and key; it does not take a GitHub token. |
| F15 | The `DEFAULT_MODEL` of all 12 phase files is `GithubModels.GPT_4_1` or `GPT_4_1_MINI`. `get_selected_model` returns the first enum of the catalog that has the id (OpenAI, Google, Anthropic, Mistral, Cohere, Groq, Ollama, then GitHub), so `gpt-4.1-mini` and `gpt-4.1-nano`, priced as "openai" in `config/other_models.json`, route to GitHub. The active profile overrides the code default, so the retired default only runs when no profile is set. |
| F16 | Ten ids priced in `config/other_models.json` are not in the catalog: `claude-haiku-4-5`, `gpt-5-nano`, `gpt-5.4-mini`, `gpt-5.6-luna`, `gpt-5.6-terra`, `mistral-small-4-0-26-03`, `ministral-3-14b-25-12`, `mistral-large-3-25-12`, `deepseek-flash`, `deepseek-v4-pro`. The price loaders (`prices.py`, the three generators) read only `models`. |
| F17 | Google's pricing page (2026-10-27) gives a free tier for `gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3-flash-preview` and `gemini-2.5-*` (which this project's key was refused on 2026-10-28: 404, no longer available to new users), and none for `gemini-4-argon` and `gemini-3.1-pro-preview`. Free-tier content is used to improve Google's products; its rate limits are not on that page. Paid prices: `gemini-3.1-flash-lite` 0.25 in / 1.50 out, `gemini-3.8-flash` 0.75 / 3.75 until 2026-12-31 then 1.50 / 7.50, `gemini-4-argon` 2.00 / 10.00 until 2026-11-30 then 4.00 / 20.00. |
| F18 | Anthropic's OpenAI-compatible endpoint (`https://api.anthropic.com/v1/`, what `ai_sdk`'s Anthropic provider uses) takes `response_format` of type `json_schema` only with `strict: true`: missing gives a 400 "strict: Field required", false a 400 "Input should be True". With it the model returns valid JSON for the schema. Anthropic's documentation says `response_format` is ignored: checked on 2026-10-28, it is not. Without a schema Claude wraps the JSON in code fences and invents values outside the enums. |
| F19 | Anthropic's structured outputs refuse an object without `additionalProperties: false`, number limits, `maxItems` and circular references ("action -> action"). The agent's actions schema is recursive (`subactions`), so the planner and the three action steps need it unrolled (T-03.2). The Claude 5.5 models do not support forced tool use and take no `top_p`; thinking is on by default and the endpoint hides it. |

## 5. Status board

| ID | Task | Kind | Status |
|---|---|---|---|
| [T-01](T-01_dynamics-mcp/T-01_dynamics-mcp.md) | **Use the dynamics_microservice MCP tools** (epic) | epic | done (T-01.1 to T-01.8 and T-01.10 to T-01.12 on 2026-10-28, T-01.9 on 2026-10-29; findings in T-01.9) |
| [T-01.1](T-01_dynamics-mcp/T-01.1_decisions.md) | Decisions | decision | done (2026-10-27) |
| [T-01.2](T-01_dynamics-mcp/T-01.2_streamable-http-transport.md) | Streamable HTTP transport in the MCP client | code | done (2026-10-28) |
| [T-01.3](T-01_dynamics-mcp/T-01.3_server-config-and-settings.md) | Server config and settings | code | done (2026-10-28) |
| [T-01.4](T-01_dynamics-mcp/T-01.4_mcp-timeouts.md) | Timeouts and retries that fit a slow query | code | done (2026-10-28) |
| [T-01.5](T-01_dynamics-mcp/T-01.5_capabilities-and-triage-prompts.md) | Tell the agent it has Business Central data | code | done (2026-10-28) |
| [T-01.6](T-01_dynamics-mcp/T-01.6_planner-guidance-and-jobs.md) | Planner: guidance, jobs and answers | code | done (2026-10-28) |
| [T-01.10](T-01_dynamics-mcp/T-01.10_server-availability.md) | Server availability: hide, cache, check, log | code | done (2026-10-28) |
| [T-01.11](T-01_dynamics-mcp/T-01.11_tool-call-cap.md) | Cap of MCP tool calls per message | code | done (2026-10-28) |
| [T-01.12](T-01_dynamics-mcp/T-01.12_tool-call-metrics.md) | Tool call metrics | code | done (2026-10-28) |
| [T-01.7](T-01_dynamics-mcp/T-01.7_verification.md) | Verification with scripted LLMs | test | done (2026-10-28) |
| [T-01.8](T-01_dynamics-mcp/T-01.8_documentation.md) | Documentation and ADR | docs | done (2026-10-28) |
| [T-01.9](T-01_dynamics-mcp/T-01.9_first-real-run.md) | First real run | manual | done (2026-10-29: the tool path works; the open findings are in its Notes) |
| [T-02](T-02_model-catalog-refresh/T-02_model-catalog-refresh.md) | **Model catalog refresh: no GitHub Models, Google free tier by default** (epic) | epic | done (all subtasks done on 2026-10-28, closed by the maintainer on 2026-10-30; plan in [PR-004](../proposals/PR-004-model-catalog-gemini-free-tier.md)) |
| [T-02.1](T-02_model-catalog-refresh/T-02.1_decisions.md) | Decisions | decision | done (2026-10-27) |
| [T-02.2](T-02_model-catalog-refresh/T-02.2_profile-google-free.md) | Profile `google_free` | code | done (2026-10-28) |
| [T-02.3](T-02_model-catalog-refresh/T-02.3_confirm-ids.md) | Confirm the ids with the real key | manual | done (2026-10-28: free-tier Google ids and the six Anthropic ids; the paid-only Google ids dropped) |
| [T-02.4](T-02_model-catalog-refresh/T-02.4_catalog.md) | Catalog | code | done (2026-10-28) |
| [T-02.5](T-02_model-catalog-refresh/T-02.5_defaults-and-routing.md) | Defaults and routing | code | done (2026-10-28) |
| [T-02.6](T-02_model-catalog-refresh/T-02.6_prices-ratings-tokens.md) | Prices, ratings and token files | code | done (2026-10-28) |
| [T-02.7](T-02_model-catalog-refresh/T-02.7_tests-and-golden.md) | Tests and golden file | test | done (2026-10-28) |
| [T-02.8](T-02_model-catalog-refresh/T-02.8_generated-documents.md) | Generated documents | docs | done (2026-10-28) |
| [T-02.9](T-02_model-catalog-refresh/T-02.9_documentation.md) | Documentation and ADR | docs | done (2026-10-28) |
| [T-02.10](T-02_model-catalog-refresh/T-02.10_first-real-run.md) | First real run (on Claude since 2026-10-28) | manual | done (2026-10-28: the three messages on `claude_haiku` and `claude_mixed`, T-03.6) |
| [T-03](T-03_claude-provider/T-03_claude-provider.md) | **Claude as a provider** (epic) | epic | done (all subtasks done, closed by the maintainer on 2026-10-30; see [ADR-013](../decisions/ADR-013-claude-through-sanitized-structured-outputs.md)) |
| [T-03.1](T-03_claude-provider/T-03.1_decisions.md) | Decisions | decision | done (2026-10-28) |
| [T-03.2](T-03_claude-provider/T-03.2_sanitizer-and-wiring.md) | The schema sanitizer and its wiring | code | done (2026-10-28) |
| [T-03.3](T-03_claude-provider/T-03.3_tests.md) | Tests of the sanitizer and the wiring | test | done (2026-10-28) |
| [T-03.4](T-03_claude-provider/T-03.4_profile-and-price-notes.md) | The profile, the Claude notes in the price file and the generated tables | code | done (2026-10-28) |
| [T-03.5](T-03_claude-provider/T-03.5_documentation.md) | Documentation and ADR-013 | docs | done (2026-10-28) |
| [T-03.6](T-03_claude-provider/T-03.6_first-real-run-on-claude.md) | First real run on Claude | manual | done (2026-10-30) |
| [T-03.7](T-03_claude-provider/T-03.7_prices-of-the-other-claude-ids.md) | Prices of the other Claude ids | code | done (2026-10-29) |
| [T-04](T-04_llm-resilience/T-04_llm-resilience.md) | **A model out of capacity does not stop the message** (epic) | epic | done (2026-10-29; not provoked with a real 503) |
| [T-04.1](T-04_llm-resilience/T-04.1_decisions.md) | Decisions | decision | done (2026-10-29) |
| [T-04.2](T-04_llm-resilience/T-04.2_wait-and-fallback.md) | Wait, fallback models and the runner | code | done (2026-10-29) |
| [T-04.3](T-04_llm-resilience/T-04.3_tests-and-documentation.md) | Tests and documentation | test | done (2026-10-29) |
| [T-05](T-05_profiles-flows-steps/T-05_profiles-flows-steps.md) | **Structure: profiles, flows and steps as three pluggable layers** (epic) | epic | done (2026-11-04; T-05.1 to T-05.18 done on 2026-11-02, 2026-11-03 and 2026-11-04; plan in [PR-005](../proposals/PR-005-flows-steps-profiles.md)) |
| [T-05.1](T-05_profiles-flows-steps/T-05.1_decisions.md) | Decisions | decision | done (2026-11-02) |
| [T-05.2](T-05_profiles-flows-steps/T-05.2_step-registry.md) | Step registry | code | done (2026-11-02) |
| [T-05.3](T-05_profiles-flows-steps/T-05.3_folder-layout.md) | Folder layout | code | done (2026-11-02) |
| [T-05.4](T-05_profiles-flows-steps/T-05.4_config-source.md) | Config source port and file loader | code | done (2026-11-02) |
| [T-05.5](T-05_profiles-flows-steps/T-05.5_model-sets-and-resolution.md) | Model sets, profile files and model resolution | code | done (2026-11-02) |
| [T-05.6](T-05_profiles-flows-steps/T-05.6_assemble.md) | assemble() and its checks | code | done (2026-11-02) |
| [T-05.7](T-05_profiles-flows-steps/T-05.7_profiles-of-todays-flows.md) | The profiles of today's flows | code | done (2026-11-03) |
| [T-05.8](T-05_profiles-flows-steps/T-05.8_session-responses.md) | Session list of Response | code | done (2026-11-03) |
| [T-05.9](T-05_profiles-flows-steps/T-05.9_api.md) | API: profile, token, inputs, return, pause_id | code | done (2026-11-03) |
| [T-05.10](T-05_profiles-flows-steps/T-05.10_tests-and-golden.md) | Tests and golden of the profiles | test | done (2026-11-03) |
| [T-05.11](T-05_profiles-flows-steps/T-05.11_first-real-run.md) | First real run: the `special` profile | manual | done (2026-11-03) |
| [T-05.12](T-05_profiles-flows-steps/T-05.12_flows-as-json.md) | Flows as JSON | code | done (2026-11-03) |
| [T-05.13](T-05_profiles-flows-steps/T-05.13_tool-scoping.md) | Tool scoping | code | done (2026-11-03) |
| [T-05.14](T-05_profiles-flows-steps/T-05.14_prompts-per-profile.md) | Prompts per profile | code | done (2026-11-03) |
| [T-05.15](T-05_profiles-flows-steps/T-05.15_metrics-and-hash.md) | Metrics, profile hash and reserved data fields | code | done (2026-11-03) |
| [T-05.16](T-05_profiles-flows-steps/T-05.16_steps-as-json.md) | Steps as JSON declarations | code | done (2026-11-04) |
| [T-05.17](T-05_profiles-flows-steps/T-05.17_commands-and-tables.md) | Commands and generated tables | code | done (2026-11-04) |
| [T-05.18](T-05_profiles-flows-steps/T-05.18_documentation.md) | Documentation and ADR-015 | docs | done (2026-11-04) |
| [T-06](T-06_redesign/T-06_redesign.md) | **Redesign: the new flows, steps, prompts and profiles** (epic) | epic | awaiting-user (the maintainer reads the prompts and ticks the points) |
| [T-06.1](T-06_redesign/T-06.1_specification.md) | Specification of the new flows | decision | done (2026-11-04) |
| [T-06.2](T-06_redesign/T-06.2_message-set.md) | The fixed set of messages | test | done (2026-11-04) |
| [T-06.3](T-06_redesign/T-06.3_new-steps.md) | New steps | code | done, no change |
| [T-06.4](T-06_redesign/T-06.4_refine-prompts.md) | Refine the prompts, one step at a time | code | in-progress (6 changes done 2026-11-09; waits for the maintainer to read them) |
| [T-06.5](T-06_redesign/T-06.5_new-flows-and-profiles.md) | The new flows and profiles | code | done, no change |
| [T-06.6](T-06_redesign/T-06.6_real-run-and-comparison.md) | Real run and comparison | manual | awaiting-user (runs done 2026-11-09; the maintainer ticks the points) |
| [T-06.7](T-06_redesign/T-06.7_documentation.md) | Documentation | docs | done (2026-11-09) |
| [T-06.8](T-06_redesign/T-06.8_runtime-folder-layout.md) | Runtime folder layout | code | done (2026-11-09) |
| [T-07](T-07_mcp-job-follow-up/T-07_mcp-job-follow-up.md) | **The follow-up of an MCP job is code, chosen per server** (epic) | epic | awaiting-user (every task done on 2026-11-11; the maintainer decides to close it: no real job was seen, T-07.9; [ADR-018](../decisions/ADR-018-mcp-job-follow-up-per-server.md)) |
| [T-07.1](T-07_mcp-job-follow-up/T-07.1_decisions.md) | Decisions | decision | done (2026-11-11) |
| [T-07.2](T-07_mcp-job-follow-up/T-07.2_dynamics-contract.md) | Ask the Dynamics service for its contract | manual | done (2026-11-11) |
| [T-07.3](T-07_mcp-job-follow-up/T-07.3_protocol-interface.md) | The protocol interface, `none` and the `job_protocol` field | code | done (2026-11-11) |
| [T-07.4](T-07_mcp-job-follow-up/T-07.4_follow-up-engine.md) | The follow-up engine | code | done (2026-11-11) |
| [T-07.5](T-07_mcp-job-follow-up/T-07.5_dynamics-protocols.md) | The protocols `dynamics_pending` and `dynamics_v1` | code | done (2026-11-11) |
| [T-07.6](T-07_mcp-job-follow-up/T-07.6_operator-prompt.md) | The operator prompt without job rules | code | done (2026-11-11) |
| [T-07.7](T-07_mcp-job-follow-up/T-07.7_tests.md) | Tests with a fake server per protocol | test | done (2026-11-11) |
| [T-07.10](T-07_mcp-job-follow-up/T-07.10_shipment-tools.md) | Offer the shipment tools | code | done (2026-11-11) |
| [T-07.11](T-07_mcp-job-follow-up/T-07.11_recall-tools.md) | Tools that are called again, not read as a job | code | done (2026-11-11) |
| [T-07.8](T-07_mcp-job-follow-up/T-07.8_documentation.md) | Documentation | docs | done (2026-11-11) |
| [T-07.9](T-07_mcp-job-follow-up/T-07.9_first-real-run.md) | First real run | manual | done (2026-11-11) with a gap: no job occurred |
| [T-08](T-08_fast-tool-path/T-08_fast-tool-path.md) | **A fast tool path as a common module; profiles choose its MCP servers and steps** (epic) | epic | in-progress (planned 2026-11-11; T-08.1 done the same day, [ADR-019](../decisions/ADR-019-fast-tool-path.md) accepted; nothing built) |
| [T-08.1](T-08_fast-tool-path/T-08.1_decisions.md) | Decisions | decision | done (2026-11-11) |
| [T-08.2](T-08_fast-tool-path/T-08.2_duration-ms.md) | `duration_ms` in the LLM call record | code | done (2026-11-11) |
| [T-08.3](T-08_fast-tool-path/T-08.3_direct-tool-call.md) | The direct tool call and the executor | code | done (2026-11-11), 39 s to 23 s measured |
| [T-08.4](T-08_fast-tool-path/T-08.4_read-only-tools.md) | Read-only tools | code | done (2026-11-11) |
| [T-08.5](T-08_fast-tool-path/T-08.5_fast-flow-and-profile.md) | The fast flow, its steps and the profile | code | done |
| [T-08.6](T-08_fast-tool-path/T-08.6_tests-and-golden.md) | Tests and the golden file | test | done |
| [T-08.7](T-08_fast-tool-path/T-08.7_tuning-on-real-models.md) | Tuning on the real models | manual | done |
| [T-08.8](T-08_fast-tool-path/T-08.8_documentation.md) | Documentation | docs | done |
| [T-08.9](T-08_fast-tool-path/T-08.9_first-real-run.md) | First real run of the profile | manual | done |
| [T-08.10](T-08_fast-tool-path/T-08.10_profile-own-steps.md) | A profile's own steps run | code | done (2026-11-11) |
| [T-08.11](T-08_fast-tool-path/T-08.11_triage-profile.md) | The profile with the triage (`dynamics_fast_triage`) | code | done |
| [T-09](T-09_domain-base-objects/T-09_domain-base-objects.md) | **The domain layer as base objects, written from scratch (epic)** | epic | done (2026-11-17; every task but the cancelled T-09.10 done, [ADR-020](../decisions/ADR-020-domain-base-objects.md) accepted: 218 modules and 1972 tests under `domain/` and `tests/domain/`; the pull request and the `application/` redesign are next) |
| [T-09.1](T-09_domain-base-objects/T-09.1_decisions.md) | Decisions | decision | done (2026-11-16) |
| [T-09.13](T-09_domain-base-objects/T-09.13_fresh-start-preparation.md) | Fresh-start preparation | code | done (2026-11-16) |
| [T-09.2](T-09_domain-base-objects/T-09.2_layer-and-shape-test.md) | The guard tests (layers, shape, schema, purity) | test | done (2026-11-16) |
| [T-09.3](T-09_domain-base-objects/T-09.3_foundation-layers.md) | `_shared`, `user`, `llm/_shared`, `prompt`, `movement` | code | done (2026-11-17) |
| [T-09.4](T-09_domain-base-objects/T-09.4_llm-request-response.md) | `llm/request` and `llm/response` | code | done (2026-11-17) |
| [T-09.5](T-09_domain-base-objects/T-09.5_model-set-and-mcp.md) | `model_set` and `mcp` | code | done (2026-11-17) |
| [T-09.6](T-09_domain-base-objects/T-09.6_step-and-flow.md) | `step` and `flow` | code | done (2026-11-17) |
| [T-09.7](T-09_domain-base-objects/T-09.7_profile-and-agent.md) | `profile` and `agent_configuration` | code | done (2026-11-17) |
| [T-09.8](T-09_domain-base-objects/T-09.8_session.md) | `session` | code | done (2026-11-17) |
| [T-09.9](T-09_domain-base-objects/T-09.9_operations.md) | `operations` | code | done (2026-11-17) |
| [T-09.11](T-09_domain-base-objects/T-09.11_documentation.md) | Documentation and ADR | docs | done (2026-11-17) |
| [T-09.12](T-09_domain-base-objects/T-09.12_verification.md) | Verification | test | done (2026-11-17) |
| [T-09.10](T-09_domain-base-objects/T-09.10_remove-shims.md) | Remove the shims | code | cancelled (2026-11-16) |
| [T-10](T-10_application-layer/T-10_application-layer.md) | **The application layer, infrastructure and composition root, written from scratch (epic)** | epic | planned (2026-11-18; T-10.1 done, 20 task files written, [ADR-021](../decisions/ADR-021-application-layer.md) accepted; nothing built; no real run until the maintainer asks) |
| [T-10.1](T-10_application-layer/T-10.1_decisions.md) | Decisions | decision | done (2026-11-18) |
| [T-10.20](T-10_application-layer/T-10.20_domain-additions.md) | Domain additions (requests R1 to R6) | code | done (2026-11-18) |
| [T-10.2](T-10_application-layer/T-10.2_guard-tests.md) | The guard tests and the empty skeleton | test | done (2026-11-18) |
| [T-10.3](T-10_application-layer/T-10.3_dtos-ports-settings.md) | L0 to L2: `dtos`, `ports`, `settings`, `messages`, `mappers` | code | done (2026-11-18) |
| [T-10.4](T-10_application-layer/T-10.4_tools-and-metrics.md) | L3: `tools` and `metrics` | code | done (2026-11-18) |
| [T-10.5](T-10_application-layer/T-10.5_llm-call.md) | L4: `llm_call` | code | done (2026-11-18) |
| [T-10.6](T-10_application-layer/T-10.6_llm-steps.md) | L5 part 1: `steps` that call a model | code | done (2026-11-18) |
| [T-10.7](T-10_application-layer/T-10.7_code-steps.md) | L5 part 2: `steps/code` | code | done (2026-11-18) |
| [T-10.8](T-10_application-layer/T-10.8_flow-run.md) | L6: `flow_run` | code | done (2026-11-18) |
| [T-10.9](T-10_application-layer/T-10.9_assembly.md) | L6: `assembly` | code | done (2026-11-18) |
| [T-10.10](T-10_application-layer/T-10.10_profile-run.md) | L7: `profile_run` | code | done (2026-11-18) |
| [T-10.11](T-10_application-layer/T-10.11_service.md) | L8: `service` and `inspection` | code | done (2026-11-18) |
| [T-10.12](T-10_application-layer/T-10.12_infra-outbound-core.md) | `infrastructure/outbound`: config, clock, ids, random, LLM, usage | code | done (2026-11-18) |
| [T-10.13](T-10_application-layer/T-10.13_infra-mcp.md) | `infrastructure/outbound/mcp` | code | done (2026-11-18) |
| [T-10.14](T-10_application-layer/T-10.14_infra-inbound-and-composition.md) | `infrastructure/inbound` and `composition_root` | code | done (2026-11-18) |
| [T-10.15](T-10_application-layer/T-10.15_scripts.md) | Scripts | code | done (2026-11-18) |
| [T-10.16](T-10_application-layer/T-10.16_golden-and-behaviour.md) | The golden file and the behaviour check | test | done (2026-11-19) |
| [T-10.17](T-10_application-layer/T-10.17_documentation.md) | Documentation | docs | done (2026-11-19) |
| [T-10.18](T-10_application-layer/T-10.18_first-real-run.md) | The first real run | test | done (2026-11-20) |
| [T-10.19](T-10_application-layer/T-10.19_verification.md) | Verification and the end of `old/` | test | checks done (2026-11-20); old/ waits for the maintainer |
| [T-11.1](T-11_application-regroup/T-11.1_engine-and-gateways.md) | `application/` regrouped in `engine/`, `gateways/` and `service/` | code | done (2026-11-23) |
| [T-11.2](T-11_application-regroup/T-11.2_pure-objects-to-domain.md) | What is pure in `application/` goes to `domain/` | code | done (2026-11-23) |
| [T-11.3](T-11_application-regroup/T-11.3_fewer-objects.md) | Fewer objects in `application/` (low-risk merges) | code | done (2026-11-23) |
| [T-11.4](T-11_application-regroup/T-11.4_readable-code.md) | Readable explicit code enforced on `application/` and `domain/` | code | done (2026-11-23) |
| [T-11.5](T-11_application-regroup/T-11.5_class-usage-comments.md) | Where each class is used, written above it | code | done (2026-11-23) |
| [T-11.6](T-11_application-regroup/T-11.6_no-service-folder.md) | No `service/` folder: each file in the folder that fits | code | done (2026-11-23) |
| [T-11.7](T-11_application-regroup/T-11.7_functions-not-objects.md) | An object only where something is stored: functions in `application/` | code | done (2026-11-23) |
| [T-11.8](T-11_application-regroup/T-11.8_helpers-folders.md) | The modules of functions are in `helpers/` folders | code | done (2026-11-23) |
| [T-11.9](T-11_application-regroup/T-11.9_helper-function-comments.md) | The usage comment above each helper function | code | done (2026-11-24) |
| [T-12](T-12_three-module-layout/T-12_three-module-layout.md) | **Three modules: engine, session_runtime and client_connection** (epic) | epic | in-progress (planned 2026-11-24; T-12.1 done, Q14 answered; plan in [PR-006](../proposals/PR-006_engine-and-session-runtime-tree.md)) |
| [T-12.1](T-12_three-module-layout/T-12.1_decisions.md) | Decisions | decision | done (2026-11-24, Q14) |
| [T-12.2](T-12_three-module-layout/T-12.2_guard-tests.md) | The guard tests of the plan | test | done (2026-11-24) |
| [T-12.3](T-12_three-module-layout/T-12.3_layout-tools.md) | The tools: `check_layout.py` and `move_layout.py` | code | done (2026-11-24) |
| [T-12.4](T-12_three-module-layout/T-12.4_engine-domain.md) | Move: `engine/domain` | code | done (2026-11-24, not committed) |
| [T-12.5](T-12_three-module-layout/T-12.5_runtime-domain.md) | Move: `session_runtime/domain` | code | done (2026-11-24) |
| [T-12.6](T-12_three-module-layout/T-12.6_engine-application.md) | Move: `engine/application` | code | done (2026-11-24) |
| [T-12.7](T-12_three-module-layout/T-12.7_runtime-application.md) | Move: `session_runtime/application` | code | done (2026-11-24) |
| [T-12.8](T-12_three-module-layout/T-12.8_infrastructure-moves.md) | Move: the adapters | code | done (2026-11-24) |
| [T-12.9](T-12_three-module-layout/T-12.9_resources-to-root.md) | `resources/` at the root | code | done (2026-11-24; Dockerfile not built) |
| [T-12.10](T-12_three-module-layout/T-12.10_composition-root.md) | `composition_root` in the layout of the Go project | code | done (2026-11-25; Dockerfile not built) |
| [T-12.11](T-12_three-module-layout/T-12.11_decouple-names-and-pauses.md) | `KnownNames` and the pause conditions | code | done (2026-11-25) |
| [T-12.12](T-12_three-module-layout/T-12.12_generic-response.md) | `GenericResponse` and the default response | code | done (2026-11-25) |
| [T-12.13](T-12_three-module-layout/T-12.13_engine-catalog-and-reload.md) | Engine: the catalog and the reload | code | done (2026-11-25) |
| [T-12.14](T-12_three-module-layout/T-12.14_engine-inbound-doors.md) | Engine: the inbound doors | code | done (2026-11-25) |
| [T-12.15](T-12_three-module-layout/T-12.15_runtime-outbound-platform.md) | Runtime: the platform ports | code | done (2026-11-25) |
| [T-12.16](T-12_three-module-layout/T-12.16_runtime-outbound-model.md) | Runtime: the model port | code | done (2026-11-25) |
| [T-12.17](T-12_three-module-layout/T-12.17_runtime-outbound-tools-and-usage.md) | Runtime: the tools and usage ports | code | done (2026-11-25) |
| [T-12.18](T-12_three-module-layout/T-12.18_selector-and-snapshot.md) | The selector reads the current snapshot | code | done (2026-11-25) |
| [T-12.19](T-12_three-module-layout/T-12.19_client-link.md) | The link client to runtime | code | done (2026-11-25) |
| [T-12.20](T-12_three-module-layout/T-12.20_definitions-and-admin.md) | Definitions that change while running, and the admin door | code | done (2026-11-25) |
| [T-12.21](T-12_three-module-layout/T-12.21_tests-and-golden.md) | Tests tree and golden file | test | done (2026-11-25) |
| [T-12.22](T-12_three-module-layout/T-12.22_scripts-and-usage-comments.md) | Scripts and the usage comments | code | done (2026-11-26) |
| [T-12.23](T-12_three-module-layout/T-12.23_documentation.md) | Documentation and ADR | docs | done (2026-11-26) |
| [T-12.24](T-12_three-module-layout/T-12.24_verification.md) | Verification | test | done (2026-12-02) |
| [T-13](T-13_web-ui/T-13_web-ui.md) | **`web_ui`: a developer web project to see the configuration and follow every message live** (epic) | epic | planned (2026-11-30; T-13.1 done, [ADR-023](../decisions/ADR-023-web-ui.md) accepted; nothing built; no real run until the maintainer asks) |
| [T-13.1](T-13_web-ui/T-13.1_decisions.md) | Decisions | decision | done (2026-11-30) |
| [T-13.2](T-13_web-ui/T-13.2_service-switches.md) | The switches of the service | code | done (2026-11-30) |
| [T-13.3](T-13_web-ui/T-13.3_trace-model-and-store.md) | The trace: events, port and store | code | done (2026-11-30) |
| [T-13.4](T-13_web-ui/T-13.4_trace-emission.md) | Emission in the runner | code | done (2026-11-30) |
| [T-13.5](T-13_web-ui/T-13.5_trace-routes.md) | The trace routes | code | done (2026-11-30) |
| [T-13.6](T-13_web-ui/T-13.6_dashboard-views.md) | The dashboard views of the service | code | done (2026-11-30) |
| [T-13.7](T-13_web-ui/T-13.7_admin-versions.md) | Admin routes: create-only and dependents | code | done (2026-11-30) |
| [T-13.8](T-13_web-ui/T-13.8_web-scaffold.md) | `web_ui/`: the project and its guards | code | done (2026-12-01) |
| [T-13.9](T-13_web-ui/T-13.9_web-domain-and-application.md) | `web_ui/`: domain and application | code | done (2026-12-01) |
| [T-13.10](T-13_web-ui/T-13.10_web-contracts-and-bff.md) | `web_ui/`: contracts, handlers, clients and composition roots | code | done (2026-12-01) |
| [T-13.11](T-13_web-ui/T-13.11_dashboard-screens.md) | `web_ui/`: the Dashboard screens | code | done (2026-12-01) |
| [T-13.12](T-13_web-ui/T-13.12_testing-screens.md) | `web_ui/`: the Testing screens | code | done (2026-12-01) |
| [T-13.13](T-13_web-ui/T-13.13_definition-forms.md) | `web_ui/`: new tagged versions of definitions | code | done (2026-12-01) |
| [T-13.14](T-13_web-ui/T-13.14_deployment-and-documents.md) | Deployment files, scripts, CI and documents | docs | done (2026-12-02) |
| [T-13.15](T-13_web-ui/T-13.15_verification.md) | Verification | test | todo |
| [T-14](T-14_agent-response/T-14_agent-response.md) | **`user_goal.agent_response`: the reply gets its own field; `expected_outcome` stays as the outcome the user wants** (epic) | epic | done (2026-12-03; T-14.1 to T-14.8 done; scripted tests, one real run of `chat` and `special`, one real message traced on `default` (the triage left `agent_response` empty, `expected_outcome` kept), and all five Claude profiles run for real on 2026-12-03 (42 messages, $1.29); nothing committed) |
| [T-14.1](T-14_agent-response/T-14.1_decisions.md) | Decisions | decision | done (2026-12-02) |
| [T-14.2](T-14_agent-response/T-14.2_domain-and-schema.md) | Domain object, schema and the place the reply is read | code | done (2026-12-02) |
| [T-14.3](T-14_agent-response/T-14.3_scripts-and-tests.md) | `mock_llm.py` and the tests that build a goal | code | done (2026-12-02) |
| [T-14.4](T-14_agent-response/T-14.4_prompts.md) | The prompts | code | done (2026-12-02) |
| [T-14.5](T-14_agent-response/T-14.5_golden-file.md) | The golden file | test | done (2026-12-02) |
| [T-14.6](T-14_agent-response/T-14.6_web-ui-fixtures.md) | `web_ui/`: the recorded contract fixtures | code | done (2026-12-02) |
| [T-14.7](T-14_agent-response/T-14.7_documentation.md) | Documentation and ADR | docs | done (2026-12-02) |
| [T-14.8](T-14_agent-response/T-14.8_verification.md) | Verification | test | done (2026-12-03) |
| [T-15](T-15_resource-packs/T-15_resource-packs.md) | **Resource packs: the configuration is a set of self-contained plugins (`<pack>-<profile>` names, a broken pack stops the service)** (epic, T-15.1 to T-15.13 in its table) | epic | todo (planned 2026-12-21; [ADR-025](../decisions/ADR-025-resource-packs.md) accepted; nothing built) |
| [T-15.1](T-15_resource-packs/T-15.1_decisions.md) | Decisions (Q16 answered, 35 rows) | decision | done (2026-12-21; the three follow-up points confirmed) |
| [T-15.2](T-15_resource-packs/T-15.2_pack-model.md) | Pack model | code | done (2026-12-21; venv recreated, `Pack` and the profile public name; 4,171 tests pass) |
| [T-15.3](T-15_resource-packs/T-15.3_loader.md) | Loader: one pack, then all the packs | code | done (2026-12-21; `PackConfigSource`, `load_packs`; 4,203 tests pass) |
| [T-15.4](T-15_resource-packs/T-15.4_assembly-and-startup.md) | Assembly and start-up | code | done (2026-12-21; the engine side: `PackAssembler`, start-up and reload rules; 4,226 tests pass) |
| [T-15.5](T-15_resource-packs/T-15.5_definitions-and-admin.md) | Definitions service and admin routes | code | done |
| [T-15.6](T-15_resource-packs/T-15.6_move-default.md) | Move default into packs/default | code | done |
| [T-15.7](T-15_resource-packs/T-15.7_move-dynamics-and-robot.md) | Move the Dynamics and robot packs | code | done |
| [T-15.8](T-15_resource-packs/T-15.8_global-config-and-scripts.md) | Global prices, the scripts and the tools | code | done |
| [T-15.9](T-15_resource-packs/T-15.9_names-in-every-consumer.md) | The new names in every consumer (stop for review after this) | test | done |
| [T-15.10](T-15_resource-packs/T-15.10_packs-as-packages.md) | Packs as packages | code | done |
| [T-15.11](T-15_resource-packs/T-15.11_delivery.md) | Delivery: requirements, tokens and the image | docs | done |
| [T-15.12](T-15_resource-packs/T-15.12_documentation.md) | Documentation | docs | done |
| [T-15.13](T-15_resource-packs/T-15.13_verification.md) | Verification | test | done |
| [T-15.14](T-15_resource-packs/T-15.14_runtime-per-pack.md) | The runtime holds one configuration per pack, serves from the packs; the profile is compulsory (found in T-15.4) | code | done (2026-12-22; the service runs on packs when a `packs/` folder exists) |
| [T-15.15](T-15_resource-packs/T-15.15_packs-hold-only-what-they-use.md) | A pack holds only what it uses (`default` excepted) | code | done (2026-12-22) |
