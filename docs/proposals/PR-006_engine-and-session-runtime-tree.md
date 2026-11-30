# PR-006 draft: engine, session_runtime and client_connection

Status: **built (2026-11-26, epic T-12, [ADR-022](../decisions/ADR-022-three-modules.md))**; the text below is the proposal as it was written on 2026-11-23 and is kept as history (the real tree is in [engine.md](../architecture/engine.md), [session-runtime.md](../architecture/session-runtime.md) and [client-connection.md](../architecture/client-connection.md)). Original status: proposal, nothing moved. Generated from the real files by mapping each one to its new place and checking the import rules. Files listed: 456 (engine 237, session_runtime 205, client_connection 14); 117 of them are new (engine 56, session_runtime 53, client_connection 8). `__init__.py` files are not listed. Every old file of `domain/`, `application/` and `infrastructure/` has exactly one new place and no two files share one.

## 1. The idea

Three modules that behave like three projects inside one:

| Module | Is | Meaning |
|---|---|---|
| **engine** | what the agent IS and CAN DO | All configuration that is loaded and can change while running (profiles, flows, steps, model sets, MCP servers, prompts, schemas, prices), the assembly that checks it, the catalog that holds the current snapshot, and the capabilities it describes (LLM client, MCP client, usage, files, clock, ids). |
| **session_runtime** | what the agent DOES for a session | Sessions and messages, the **selector** (which profile, flow, steps, models and tools a message gets from the current snapshot) and the runner. |
| **client_connection** | what the client touches | HTTP routes, envelope, correlation id, admin routes. |

`composition_root` builds the three and plugs them together.

Every module has the same shape: `domain`, `application` (inbound and outbound **ports**, **dtos** and **mappers**) and `infrastructure/inbound` and `infrastructure/outbound`.

- **infrastructure/inbound**: the adapters that RECEIVE a call (HTTP request, direct call from the module above, file change).
- **infrastructure/outbound**: the adapters that MAKE a call (SDK, files, MCP, direct call to the module below).
- **mappers/inbound**: raw data that arrives -> dtos -> domain objects, and domain results -> dtos. **mappers/outbound**: domain objects -> dtos -> what the outside understands, and what comes back (raw provider JSON, a MCP result, another module's dtos) -> domain objects.

The connection between two modules is plain code, not HTTP: the upper module's OUTBOUND adapter (`engine_link`, `session_runtime_link`) calls the lower module's INBOUND adapter (`session_runtime_link`, `client_link`). Each side has its own ports and dtos, so a module never reaches into the other one.

## Dependency rules

| From | May import | May not import |
|---|---|---|
| `engine` | itself | `session_runtime`, `client_connection`, `composition_root` |
| `session_runtime` | itself; `engine/domain` (the shared kernel: profile, flow, step and model objects are declarations both sides read); `engine`'s inbound dtos and inbound infrastructure, and only from `infrastructure/outbound/engine_link`, `ports/outbound`, `dtos/outbound` and `mappers/outbound` | `client_connection`; any other part of the engine |
| `client_connection` | itself; `session_runtime`'s inbound dtos and inbound infrastructure, and only from `infrastructure/outbound/session_runtime_link`, `ports/outbound` and `mappers` | `engine`; any other part of the runtime |
| `composition_root` | all | nothing is forbidden |

Inside each module: `infrastructure -> application -> domain`; infrastructure never imports domain.

Shared kernel: if the runtime must not read `engine/domain` at all, every declaration object (profile, flow, step, model set, prompt, MCP server) would need a copy on the runtime side and the two would have to be mapped. I kept the shared kernel; it is the one place where the three-projects image bends.

## Profiles, flows and steps that change while the service runs

- The engine keeps ONE current `ConfigurationSnapshot` (version, `AssemblyResult`, fingerprint) in `ConfigurationCatalog`.
- **Change it**: `DefinitionsInboundPort` (`upsert` / `remove` of a profile, flow, step, model set, MCP server, prompt, state fields or price list, one definition dto per kind, a mapper per kind). `DefinitionsService` validates, `DefinitionFileWriter` writes the file, then `ConfigurationReloader` assembles again.
- **Reload**: `ConfigurationInboundPort.reload()`, or `ConfigWatcher` (inbound infrastructure) when the fingerprint of the files changes. A new snapshot where `default` cannot run is refused and the old one stays.
- The runtime asks for the current snapshot once per message (`ConfigurationPort`). `ConfigurationSelector` turns the request into a `Selection` (profile, built flow, snapshot version) with `ProfileGate`, `FlowBuilder`, `StepBuilder`, `ToolScopes` and `resolve_models`.
- A run (a message in flight or a paused run) keeps the snapshot it started with: the configuration of a flow that is executing never changes under it (Q14-7). A paused run records `snapshot_version` and the engine keeps an old snapshot while any pause refers to it, up to 3; beyond that the oldest pauses are discarded (`discarded_pause`) and the user is told. A run in progress is never touched. A change takes effect for the runs that start after it.

## The answer of a model

- **engine**: `llm/request` (generic) and `GenericResponse` (text, raw JSON, token usage). `LLMOutboundPort.ask` returns it. A more specific response can be added later next to it.
- **session_runtime/domain/base_objects/default_response**: the answer the steps that are in the project today give (`Response` and its parts: action, constraints, next_step, task_category, user_goal, mcp_routing, missing_information, safety_and_validation). `DefaultResponseMapper` turns a `GenericResponse` into it with `Response.from_model_json`. The RUNTIME decides what to do when a call fails (Q14-6 C): `ModelCaller`, `RetryingCaller`, `FallbackCaller` and `RetryWait` move to `session_runtime/application/runtime/model`, and so do the retry rules, the apology and `AgentFailure`. The engine answers ONE call to ONE named model (`ModelCallService`), classifies a failure into a `FailureKind` (`classify_failure` stays in the engine) and retries nothing. A refused answer is read by `DefaultResponseMapper` in the runtime, which retries the same model and ends as `BAD_ANSWER` as today. `GenericResponse` carries the text, the raw JSON, the token usage and metadata (model, provider, duration, finish reason).
- **session_runtime/domain/base_objects/session_objects**: the rest (flow run state, session, user, movement, profile access, tool call, selection).

## What is not a pure move

1. `KnownNames` (engine): `check_known_names` imported the runtime tables of code steps and named functions; it takes the names as an argument and `composition_root` builds them from the runtime tables.
2. `PauseConditionName.holds(state)` read `FlowState`: the enum keeps the names, the rule moves to `pause_conditions.py` in the runtime.
3. `LLMOutboundPort` and the Vercel adapter use `GenericResponse` (see above); the retry and fallback code of `gateways/model` moves to `session_runtime/application/runtime/model` (the engine makes one call to one model); `gateways/` is renamed `services/` (Q14-3); `Intent` stays in the engine (`Request` and `Step` use it); `DirectCall` and `DirectToolCall` move to the runtime.
4. The runtime reaches the engine through its own outbound ports, dtos, mappers and `engine_link` adapters, and `client_connection` reaches the runtime through `SessionRuntimePort` and `ConfigurationAdminPort`. Today 80 in 32 files of the runtime and the client reach engine or runtime internals directly. These are the targets the imports must be rewired from:

```
   engine/application/dtos/outbound/llm.py <- 12 files
   engine/application/dtos/outbound/tools.py <- 1 files
   engine/application/dtos/outbound/usage.py <- 3 files
   engine/application/ports/outbound/clock_port.py <- 3 files
   engine/application/ports/outbound/ids_port.py <- 3 files
   engine/application/ports/outbound/llm_port.py <- 4 files
   engine/application/ports/outbound/mcp_tools_port.py <- 13 files
   engine/application/ports/outbound/random_port.py <- 3 files
   engine/application/ports/outbound/resource_port.py <- 2 files
   engine/application/services/clock/current_date_text.py <- 2 files
   engine/application/services/files/schema_loader.py <- 2 files
   engine/application/services/settings/agent_settings.py <- 11 files
   engine/application/services/tools/context_tool_activity.py <- 6 files
   engine/application/services/tools/scoped_tools.py <- 1 files
   engine/application/services/tools/tool_servers.py <- 8 files
   engine/application/services/tools/tool_wait_limit.py <- 2 files
   engine/application/services/usage/usage_report.py <- 2 files
   session_runtime/application/ports/inbound/session_port.py <- 2 files
```

5. `AssemblyResult` and `BuiltFlow` become domain value objects. `AssemblyReport`, `TokensUsage`, `PriceList`, `Gesture` and `Pause` are frozen, so they move from `entities/` to `value_objects/`.
6. `speech_rate` and `history_limit` move to `engine/domain/base_objects/settings` (`AgentSettings` reads them); `domain/operations/metrics` and `failure` move to the engine (the model gateway and the usage dtos use them).
7. `MessageAnswer` becomes a mapper of `client_connection`; the HTTP files stay in `infrastructure/inbound/http`.
8. `OutboundAdapters` and `ApplicationServices` of `composition_root` are split as in section 5; tests that gave a fake for every port give the new containers.
9. `application/engine` becomes `session_runtime/application/runtime`; `resources/` goes to the root and `ProjectPaths` gives `FileResources` and `FileConfigSource` `<root>/resources`.

## 2. engine

```
engine/   # PLATFORM + WHAT THE AGENT IS AND CAN DO: loaded configuration, assembly, catalog, LLM/MCP/usage clients, files, clock, ids. Imports nothing from the other modules.
├── application/   # what the engine does: its doors in and out (ports, dtos, mappers), the services that use them, the assembly and the catalog | used by: composition_root, engine/infrastructure/outbound/clock, engine/infrastructure/outbound/config +13 more
│   ├── assembly/   # builds the whole agent from the files once and refuses what cannot work | used by: composition_root
│   │   ├── helpers/   # functions that belong to no single object | used by: engine/application/assembly
│   │   │   ├── build_config_objects.py   [build_config_objects()]   # Each file of the snapshot into its domain object (`from_dict`) | used by: agent_assembler
│   │   │   └── check_known_names.py   [check_known_names()]   # CHANGED (takes KnownNames instead of importing the runtime tables): The names a declaration may use that only the application knows: the functions an LLM step names (`input`, `apply`, `extra`, the tables of `named_f... | used by: agent_assembler
│   │   └── agent_assembler.py   [AgentAssembler]   # CHANGED (takes KnownNames): Builds the whole agent from the files, once, at start, and refuses what cannot work: every file into its object, the checks over objects of `operat... | used by: application_services
│   ├── catalog/   # holds the CURRENT configuration snapshot and swaps it when a definition changes or a reload is asked
│   │   ├── configuration_catalog.py   [ConfigurationCatalog]   # NEW: Holds the ONE current snapshot and swaps it atomically under a lock | used by: ConfigurationService, ConfigurationReloader
│   │   ├── configuration_reloader.py   [ConfigurationReloader, ReloadReport]   # NEW: Loads and assembles again, refuses a snapshot where `default` cannot run, computes the change, swaps | used by: ConfigurationService, DefinitionsService, ConfigWatcher
│   │   ├── configuration_service.py   [ConfigurationService]   # NEW: Implements the configuration door: current snapshot, reload, version | used by: ConfigurationLinkAdapter, composition_root
│   │   └── definitions_service.py   [DefinitionsService]   # NEW: Implements the definitions door: validate, write the file, reload | used by: DefinitionsLinkAdapter, composition_root
│   ├── dtos/   # plain data that crosses a door | used by: composition_root, engine/application/assembly/helpers, engine/application/ports/inbound +14 more
│   │   ├── inbound/   # data that arrives through an inbound port
│   │   │   ├── configuration/   # the current configuration and its reload
│   │   │   │   ├── configuration_snapshot_dto.py   [ConfigurationSnapshotDTO]   # NEW: The current snapshot as plain data (profiles, flows, steps, models, tools, version) | used by: ConfigurationInboundPort, runtime's ConfigurationSnapshotMapper
│   │   │   │   ├── reload_request_dto.py   [ReloadRequestDTO]   # NEW: Ask for a reload (all files, or only changed ones) | used by: ConfigurationInboundPort, ConfigWatcher
│   │   │   │   └── reload_response_dto.py   [ReloadResponseDTO]   # NEW: What a reload did: new version or refused, with the changes and the problems | used by: ConfigurationService, runtime's reload mapper
│   │   │   ├── definitions/   # definitions of profiles, flows, steps, models, MCP servers, prompts, state fields and prices that can be added, edited or removed at runtime
│   │   │   │   ├── definition_response_dto.py   [DefinitionResponseDTO]   # NEW: The result of an upsert or remove: done, problems found, new version | used by: DefinitionsService, runtime's DefinitionChangeMapper
│   │   │   │   ├── flow_definition_dto.py   [FlowDefinitionDTO]   # NEW: The body of a flow definition that arrives from outside, checked | used by: flow mapper, DefinitionsService, UpsertDefinitionRequestDTO
│   │   │   │   ├── mcp_server_definition_dto.py   [McpServerDefinitionDTO]   # NEW: The body of a MCP server definition that arrives from outside, checked | used by: mcp_server mapper, DefinitionsService, UpsertDefinitionRequestDTO
│   │   │   │   ├── model_set_definition_dto.py   [ModelSetDefinitionDTO]   # NEW: The body of a model set definition that arrives from outside, checked | used by: model_set mapper, DefinitionsService, UpsertDefinitionRequestDTO
│   │   │   │   ├── price_list_definition_dto.py   [PriceListDefinitionDTO]   # NEW: The body of a price list definition that arrives from outside, checked | used by: price_list mapper, DefinitionsService, UpsertDefinitionRequestDTO
│   │   │   │   ├── profile_definition_dto.py   [ProfileDefinitionDTO]   # NEW: The body of a profile definition that arrives from outside, checked | used by: profile mapper, DefinitionsService, UpsertDefinitionRequestDTO
│   │   │   │   ├── prompt_definition_dto.py   [PromptDefinitionDTO]   # NEW: The body of a prompt definition that arrives from outside, checked | used by: prompt mapper, DefinitionsService, UpsertDefinitionRequestDTO
│   │   │   │   ├── remove_definition_request_dto.py   [RemoveDefinitionRequestDTO]   # NEW: Remove one definition: its kind and name | used by: DefinitionsInboundPort, DefinitionsService
│   │   │   │   ├── state_fields_definition_dto.py   [StateFieldsDefinitionDTO]   # NEW: The body of a state fields catalog definition that arrives from outside, checked | used by: state_fields mapper, DefinitionsService, UpsertDefinitionRequestDTO
│   │   │   │   ├── step_definition_dto.py   [StepDefinitionDTO]   # NEW: The body of a step definition that arrives from outside, checked | used by: step mapper, DefinitionsService, UpsertDefinitionRequestDTO
│   │   │   │   └── upsert_definition_request_dto.py   [UpsertDefinitionRequestDTO]   # NEW: Add or replace one definition: its kind, name and body | used by: DefinitionsInboundPort, DefinitionsService, runtime's EngineDefinitionsAdapter
│   │   │   ├── model_call/   # one model call as the engine's door sees it
│   │   │   │   ├── model_call_request_dto.py   [ModelCallRequestDTO]   # NEW: One model call: the request and the ONE model to ask | used by: ModelCallInboundPort, ModelCallService
│   │   │   │   └── model_call_response_dto.py   [ModelCallResponseDTO]   # NEW: What the call came to: the generic response with tokens and metadata, or the classified failure kind | used by: ModelCallService, runtime's model mappers
│   │   │   ├── platform/   # clock, ids, random and settings values
│   │   │   │   └── platform_values_dto.py   [PlatformValuesDTO]   # NEW: Clock, ids, random and settings values the runtime asks for | used by: PlatformInboundPort, runtime's platform mapper
│   │   │   ├── tools/   # tool catalog and tool calls
│   │   │   │   ├── tool_call_request_dto.py   [ToolCallRequestDTO]   # NEW: One tool call: tool, arguments, scope | used by: ToolsInboundPort, ScopedTools
│   │   │   │   ├── tool_call_response_dto.py   [ToolCallResponseDTO]   # NEW: What a tool call returned: outcome, answer, duration | used by: ScopedTools, runtime's ToolCallMapper
│   │   │   │   └── tool_catalog_dto.py   [ToolCatalogDTO]   # NEW: The servers and tools a step may use, as shown to a model | used by: ToolsInboundPort, runtime's ToolCatalogMapper
│   │   │   └── usage/   # usage records of model and tool calls
│   │   │       └── usage_record_dto.py   [UsageRecordDTO]   # NEW: One model or tool call to report (names, tokens, cost, duration; never the user's words) | used by: UsageInboundPort, UsageReport
│   │   └── outbound/   # data this module sends through an outbound port | used by: composition_root, engine/application/assembly/helpers, engine/application/ports/inbound +14 more
│   │       ├── config.py   # What an adapter that reads the configuration exchanges with the application | used by: engine/application/assembly/helpers, engine/application/ports/outbound, engine/application/services/files +1 more
│   │       ├── llm.py   # CHANGED (exports GenericResponse, no longer Response): What an LLM adapter exchanges with the application | used by: engine/application/ports/outbound, engine/infrastructure/outbound/llm, session_runtime/application/runtime/llm +3 more
│   │       ├── tools.py   # What an MCP adapter exchanges with the application | used by: composition_root, engine/application/ports/inbound, engine/application/ports/outbound +4 more
│   │       └── usage.py   # What a usage reporter receives from the application | used by: engine/application/ports/outbound, engine/application/services/usage, engine/infrastructure/outbound/usage +2 more
│   ├── mappers/   # turn raw data into dtos and dtos into domain objects, and the way back
│   │   ├── inbound/   # raw data that arrives -> dto -> domain object, and the domain result -> dto
│   │   │   ├── configuration/   # the current configuration and its reload
│   │   │   │   └── configuration_snapshot_mapper.py   [ConfigurationSnapshotMapper]   # NEW: Turns a snapshot into its DTO | used by: ConfigurationService
│   │   │   ├── flow/   # flow definitions
│   │   │   │   └── flow_definition_mapper.py   [FlowDefinitionMapper]   # NEW: Turns the raw flow JSON into its DTO and then into the domain object (and back for the file) | used by: DefinitionsService, ConfigLoader
│   │   │   ├── mcp_server/   # MCP server definitions
│   │   │   │   └── mcp_server_definition_mapper.py   [McpServerDefinitionMapper]   # NEW: Turns the raw MCP server JSON into its DTO and then into the domain object (and back for the file) | used by: DefinitionsService, ConfigLoader
│   │   │   ├── model_set/   # model set definitions
│   │   │   │   └── model_set_definition_mapper.py   [ModelSetDefinitionMapper]   # NEW: Turns the raw model set JSON into its DTO and then into the domain object (and back for the file) | used by: DefinitionsService, ConfigLoader
│   │   │   ├── price_list/   # model price lists
│   │   │   │   └── price_list_definition_mapper.py   [PriceListDefinitionMapper]   # NEW: Turns the raw price list JSON into its DTO and then into the domain object (and back for the file) | used by: DefinitionsService, ConfigLoader
│   │   │   ├── profile/   # profile definitions
│   │   │   │   └── profile_definition_mapper.py   [ProfileDefinitionMapper]   # NEW: Turns the raw profile JSON into its DTO and then into the domain object (and back for the file) | used by: DefinitionsService, ConfigLoader
│   │   │   ├── prompt/   # prompt definitions
│   │   │   │   └── prompt_definition_mapper.py   [PromptDefinitionMapper]   # NEW: Turns the raw prompt JSON into its DTO and then into the domain object (and back for the file) | used by: DefinitionsService, ConfigLoader
│   │   │   ├── state_fields/   # the catalog of fields a step may read and write
│   │   │   │   └── state_fields_definition_mapper.py   [StateFieldsDefinitionMapper]   # NEW: Turns the raw state fields catalog JSON into its DTO and then into the domain object (and back for the file) | used by: DefinitionsService, ConfigLoader
│   │   │   └── step/   # step definitions
│   │   │       └── step_definition_mapper.py   [StepDefinitionMapper]   # NEW: Turns the raw step JSON into its DTO and then into the domain object (and back for the file) | used by: DefinitionsService, ConfigLoader
│   │   └── outbound/   # domain object -> dto -> what the outside understands, and what comes back -> domain object
│   │       ├── definitions/   # definitions of profiles, flows, steps, models, MCP servers, prompts, state fields and prices that can be added, edited or removed at runtime
│   │       │   └── definition_file_mapper.py   [DefinitionFileMapper]   # NEW: Turns a definition into the JSON text written to its file | used by: DefinitionFileWriter
│   │       ├── model/   # model requests and answers
│   │       │   └── provider_answer_mapper.py   [ProviderAnswerMapper]   # NEW: Turns the raw answer of a provider (JSON text and usage) into a GenericResponse | used by: Vercel adapter
│   │       └── tools/   # tool catalog and tool calls
│   │           └── tool_answer_mapper.py   [ToolAnswerMapper]   # NEW: Turns the raw result of an MCP call into a ToolAnswer | used by: MCP tool executor
│   ├── ports/   # doors: what the module offers (inbound) and what it needs from outside (outbound) | used by: composition_root, engine/application/services/clock, engine/application/services/files +17 more
│   │   ├── inbound/   # what OTHERS may ask of this module | used by: composition_root, engine/application/services/tools, engine/infrastructure/outbound/mcp
│   │   │   ├── configuration_port.py   [ConfigurationInboundPort]   # NEW: Door: read the current snapshot, ask for a reload, know the version | used by: implemented by ConfigurationService; called by ConfigurationLinkAdapter, ConfigWatcher
│   │   │   ├── definitions_port.py   [DefinitionsInboundPort]   # NEW: Door: add, edit or remove one definition (profile, flow, step, model set, MCP server, prompt, state fields, prices) | used by: implemented by DefinitionsService; called by DefinitionsLinkAdapter
│   │   │   ├── model_call_port.py   [ModelCallInboundPort]   # NEW: Door: ONE call to ONE named model (no retry, no fallback: the runtime decides) | used by: implemented by ModelCallService; called by ModelCallLinkAdapter
│   │   │   ├── platform_port.py   [PlatformInboundPort]   # NEW: Door: now, ids, random numbers, settings values, date text | used by: implemented by the platform services; called by PlatformLinkAdapter
│   │   │   ├── tool_activity_port.py   [ToolActivityPort]   # What the MCP adapter tells the step that is running while a tool is called, and what it asks it: the calls made, a failure that asking again cannot... | used by: context_tool_activity, mcp_adapters, tool_executor
│   │   │   ├── tools_port.py   [ToolsInboundPort]   # NEW: Door: which tools exist, the scope of a step, call a tool | used by: implemented by ToolServers and ScopedTools; called by ToolsLinkAdapter
│   │   │   └── usage_port.py   [UsageInboundPort]   # NEW: Door: record a model call or a tool call of a message | used by: implemented by UsageReport; called by UsageLinkAdapter
│   │   └── outbound/   # what this module needs from outside, written as interfaces | used by: composition_root, engine/application/services/clock, engine/application/services/files +17 more
│   │       ├── clock_port.py   [ClockPort]   # Time, and the wait | used by: composition_root, engine/application/services/clock, engine/infrastructure/outbound/clock +3 more
│   │       ├── config_source_port.py   [ConfigSourcePort]   # CHANGED (gains fingerprint() and the write methods): What the agent is made of: its profiles, flows, step declarations, model sets, MCP servers and prompts | used by: composition_root, engine/application/services/files, engine/infrastructure/outbound/config
│   │       ├── ids_port.py   [IdsPort]   # Makes the ids the service hands out, so a test can know them | used by: composition_root, engine/infrastructure/outbound/ids, session_runtime/application/runtime/metrics +1 more
│   │       ├── llm_port.py   [LLMOutboundPort]   # CHANGED (ask() returns a GenericResponse): Door: ONE stateless model call (`ask`) and whether a provider is configured (`is_available`, no network) | used by: composition_root, engine/infrastructure/outbound/llm, session_runtime/application/runtime/model +2 more
│   │       ├── mcp_tools_port.py   [McpToolsPort]   # What the agent needs from the MCP servers: which tools each one offers and a way to call one | used by: engine/application/ports/outbound, engine/application/services/tools, engine/infrastructure/outbound/llm +6 more
│   │       ├── random_port.py   [RandomPort]   # Where randomness comes from (the arm gestures) | used by: composition_root, engine/infrastructure/outbound/random, session_runtime/application/runtime/steps +1 more
│   │       ├── resource_port.py   [ResourcePort]   # The files that ship with the project (prompts, JSON schemas, price files), read by a path relative to the project root, written with `/` | used by: composition_root, engine/application/services/files, engine/infrastructure/outbound/config +2 more
│   │       ├── settings_port.py   [SettingsPort]   # The settings of a run (today environment variables) | used by: composition_root, engine/application/services/settings, engine/infrastructure/outbound/config +3 more
│   │       └── usage_reporter_port.py   [UsageReporterPort]   # Receives every LLM call and every tool call of a message | used by: langfuse, outbound_adapters, usage_report
│   └── services/   # application code that USES an outbound port and adds a policy (scope, wait budget, reading files); no technology (was gateways) | used by: composition_root, engine/application/assembly, session_runtime/application/runtime/flow +7 more
│       ├── clock/   # the current date as text for the system prompt | used by: session_runtime/application/runtime/llm, session_runtime/application/selector
│       │   └── current_date_text.py   [CurrentDateText]   # The current date and time as the system prompt says it, for example `Monday, 2026-09-21, 14:03 (UTC+02:00)` (it was `now_text` of `support/clock.py`) | used by: flow_builder, system_prompt_builder
│       ├── files/   # reads the agent's files (config, prompts, schemas, prices) through the config and resource ports | used by: composition_root, engine/application/assembly, session_runtime/application/runtime/llm +1 more
│       │   ├── config_loader.py   [ConfigLoader]   # Reads everything the agent is made of, once, through the configuration source: the profiles, flows, step declarations and model sets, and the catal... | used by: agent_assembler, application_services
│       │   ├── file_existence_check.py   [FileExistenceCheck]   # Every file of `schema/response/` a step names exists, is JSON, and has the key the step takes from it (the pieces of an answer, and the actions sch... | used by: agent_assembler, application_services
│       │   ├── price_list_loader.py   [PriceListLoader]   # What every model the service knows costs (USD per 1M tokens), read from the price files of `config/` through the resource port | used by: application_services
│       │   ├── prompt_reader.py   [PromptReader]   # Reads the prompt texts at start, through the configuration source: the prompt of each step that calls a model (`step_defs/<name>.json` names a file... | used by: agent_assembler, application_services
│       │   └── schema_loader.py   [SchemaLoader]   # A file of `schema/response/` through the resource port, read once | used by: answer_schema, flow_builder
│       ├── model/   # the engine's ONE call to ONE named model: no retry, no fallback, failures classified
│       │   └── model_call_service.py   [ModelCallService]   # NEW: Makes ONE call to ONE named model through LLMOutboundPort, classifies a failure into a FailureKind, retries nothing and falls back to nothing | used by: ModelCallLinkAdapter (through ModelCallInboundPort)
│       ├── settings/   # every AI_AGENT_* setting in one place, through the settings port | used by: composition_root, session_runtime/application/runtime/flow, session_runtime/application/runtime/model +3 more
│       │   └── agent_settings.py   [AgentSettings]   # Every setting the agent reads from the variables, in one place, through the settings port: how many requests a session remembers (`history_limit`),... | used by: composition_root, session_runtime/application/runtime/flow, session_runtime/application/runtime/model +3 more
│       ├── tools/   # tool servers shown to a model, scope, wait budget, tool activity | used by: composition_root, session_runtime/application/runtime/steps, session_runtime/application/runtime/tools +1 more
│       │   ├── context_tool_activity.py   [ContextToolActivity]   # What the MCP adapter tells the step that is running, kept in two context variables (D8) | used by: composition_root, session_runtime/application/runtime/steps, session_runtime/application/selector
│       │   ├── scoped_tools.py   [ScopedTools]   # The tools port a step sees: only the tools its scope allows | used by: tool_scopes
│       │   ├── tool_servers.py   [ToolServers]   # The MCP servers a step may use and how they are shown to the model (it was `mcp_servers.py`) | used by: session_runtime/application/runtime/steps, session_runtime/application/runtime/tools, session_runtime/application/selector
│       │   ├── tool_wait_limit.py   # Tool wait limit (no docstring: re-exports or constants) | used by: action_executor, tool_caller
│       │   └── wait_budget_holder.py   [WaitBudgetHolder]   # The budget of one message, shared by the threads that call tools: the domain budget is immutable, so a lock guards the one that is current | used by: context_tool_activity
│       └── usage/   # hands every call to the usage reporter, never failing | used by: composition_root, session_runtime/application/runtime/metrics, session_runtime/application/runtime/session
│           └── usage_report.py   [UsageReport]   # Hands every call to the usage reporter, when there is one | used by: application_services, message_metrics, message_service
├── domain/   # pure objects and rules of the engine: no I/O, no clock, no variables | used by: composition_root, engine/application/assembly, engine/application/assembly/helpers +20 more
│   ├── base_objects/   # one folder per object; each has value_objects/, entities/, errors/ and helpers/ when it needs them | used by: composition_root, engine/application/assembly, engine/application/assembly/helpers +21 more
│   │   ├── _shared/   # what every object uses: base errors and generic values | used by: engine/application/dtos/outbound, engine/application/services/files, engine/domain/base_objects/agent_configuration +19 more
│   │   │   ├── errors/   # errors this object raises | used by: engine/application/dtos/outbound, engine/application/services/files, engine/domain/base_objects/_shared +19 more
│   │   │   │   ├── config_error.py   [ConfigError]   # A file of the configuration cannot be used | used by: engine/application/dtos/outbound, engine/application/services/files, engine/domain/base_objects/agent_configuration +7 more
│   │   │   │   ├── domain_error.py   [DomainError]   # The base of every exception the domain raises | used by: engine/domain/base_objects/_shared, engine/domain/base_objects/agent_configuration, engine/domain/base_objects/profile +1 more
│   │   │   │   └── invalid_value.py   [InvalidValue]   # A value object was given a value it does not accept | used by: engine/application/services/files, engine/domain/base_objects/_shared, engine/domain/base_objects/agent_configuration +13 more
│   │   │   └── value_objects/   # immutable values, no identity | used by: engine/application/dtos/outbound, engine/domain/base_objects/agent_configuration, engine/domain/base_objects/flow +9 more
│   │   │       ├── config_snapshot.py   [ConfigSnapshot]   # Everything the agent is made of, read once at start: one dictionary per kind of file, as the files are (raw on purpose) | used by: config, profile_hash_book
│   │   │       ├── flag.py   [Flag]   # The base of the value objects that are one true-or-false (`Sensitive`, `Blocking`, `ReadyToExecute`...) | used by: session_runtime/domain/base_objects/default_response
│   │   │       ├── loaded.py   [Loaded]   # What one source gave for one kind of file: the files that could be read, and why the others could not | used by: config
│   │   │       ├── non_blank_text.py   [NonBlankText]   # The base of the value objects that are one text that is never blank (`Summary`, `ActionId`, `ToolName`...) | used by: engine/domain/base_objects/flow, engine/domain/base_objects/mcp, engine/domain/base_objects/model_set +4 more
│   │   │       ├── sha256_hex.py   [Sha256Hex]   # The base of the value objects that are a SHA-256 written in hex: exactly 64 characters, each one of `0-9a-f` (lower case) | used by: profile_hash, token_hash
│   │   │       ├── text_list.py   [TextList]   # The base of the value objects that are a list of texts (`Dependencies`, `RequiredInputs`, `RequiredServers`...) | used by: session_runtime/domain/base_objects/default_response
│   │   │       └── value_enum.py   [ValueEnum]   # The base of the enums that are the fixed values of a schema property (`status`, `tone`, `action_type`...) | used by: engine/domain/base_objects/agent_configuration, engine/domain/base_objects/flow, engine/domain/base_objects/llm +6 more
│   │   ├── agent_configuration/   # the whole loaded configuration of the agent, the report of what is wrong with it and its snapshots | used by: composition_root, engine/application/assembly, engine/application/assembly/helpers +5 more
│   │   │   ├── errors/   # errors this object raises | used by: engine/domain/base_objects/agent_configuration
│   │   │   │   └── unknown_profile.py   [UnknownProfile]   # No profile of that name is configured, or it was disabled because of a problem | used by: agent_configuration
│   │   │   ├── value_objects/   # immutable values, no identity | used by: composition_root, engine/application/assembly, engine/application/assembly/helpers +3 more
│   │   │   │   ├── assembly_report.py   [AssemblyReport]   # What was wrong when the agent was assembled: every problem found, by the file it is about (`ProblemKey`) | used by: engine/application/assembly, engine/application/assembly/helpers, engine/application/services/files +2 more
│   │   │   │   ├── assembly_result.py   [AssemblyResult]   # What assembling the agent gives: the configuration (with the report of what was wrong), the hash of each profile, what each profile does to the pro... | used by: agent_assembler, application_services, startup_report
│   │   │   │   ├── config_objects.py   [ConfigObjects]   # The files of the configuration as domain objects, by name: the ones that could be built | used by: build_config_objects
│   │   │   │   ├── configuration_change.py   [ConfigurationChange]   # NEW: What a reload changed: added, removed and changed profiles, flows, steps | used by: ConfigurationReloader, ReloadResponseDTO
│   │   │   │   ├── configuration_snapshot.py   [ConfigurationSnapshot]   # NEW: One loaded version of the configuration: version, AssemblyResult, fingerprint | used by: ConfigurationCatalog, ConfigurationReloader, ConfigurationService
│   │   │   │   ├── known_names.py   [KnownNames]   # NEW: The code steps and named functions the runtime can run, so the assembly accepts only declarations that name those | used by: check_known_names; built by composition_root from the runtime tables
│   │   │   │   ├── problem_key.py   [ProblemKey]   # What a problem of the configuration is about: a kind of file and the name of the file, written `<kind>/<name>` (`profiles/special`, `flows/fast`) | used by: engine/application/assembly, engine/application/assembly/helpers, engine/application/services/files +2 more
│   │   │   │   └── problem_kind.py   [ProblemKind]   # The kinds of file the configuration of the agent is made of | used by: engine/application/assembly, engine/application/assembly/helpers, engine/application/services/files +2 more
│   │   │   └── agent_configuration.py   [AgentConfiguration]   # Everything the configured service is made of, assembled once at start and then only read: the profiles that are fine, the flow files, the step decl... | used by: engine/application/assembly, engine/domain/base_objects/agent_configuration, session_runtime/application/runtime/profile +2 more
│   │   ├── flow/   # a flow DECLARATION (name, steps in order, pause conditions, hooks) read from flows/*.json | used by: engine/application/assembly/helpers, engine/domain/base_objects/agent_configuration, engine/domain/base_objects/profile +4 more
│   │   │   ├── value_objects/   # immutable values, no identity | used by: engine/domain/base_objects/flow, engine/domain/base_objects/profile, session_runtime/application/runtime/flow +2 more
│   │   │   │   ├── flow_name.py   [FlowName]   # The name of a flow: the name of its `flows/<name>.json` and the `flow` field of an answer (`identification`, `conversation`, `special`, `movement`,... | used by: flow, profile
│   │   │   │   ├── hook_name.py   [HookName]   # The fixed list of names a flow file may use for what is not a step: `on_pause` (turn the missing inputs into a question) and `on_resume` (decide wh... | used by: flow, pause_maker, resume_handler
│   │   │   │   ├── pause_condition_name.py   [PauseConditionName]   # CHANGED (holds() moves out, the enum keeps the names): The fixed list of named conditions a flow file may use in `pause_if` (Q07-2): a developer adds one here and in `holds` | used by: runnable_step, step_ref
│   │   │   │   ├── pause_kind.py   [PauseKind]   # What a run that stopped asked the user: for information (`input`), or for a yes or a no before it runs something (`confirmation`) | used by: answer_check, pause_maker, paused_run
│   │   │   │   └── step_ref.py   [StepRef]   # One entry of the `steps` of a flow file: which step runs at this place, and the rules of the place | used by: flow, profile, step_builder
│   │   │   └── flow.py   [Flow]   # The DECLARATION of a flow (a `flows/<name>.json`): the steps it runs in order, the rules of each place, the hooks for a run that asks the user, the... | used by: engine/application/assembly/helpers, engine/domain/base_objects/agent_configuration, engine/domain/base_objects/profile +4 more
│   │   ├── llm/   # what is exchanged with a model: the request, the generic response, tokens, cost, selected model | used by: engine/application/dtos/outbound, engine/domain/base_objects/mcp, engine/domain/base_objects/model_set +10 more
│   │   │   ├── _shared/   # values both the request and the response use (provider, cost, tokens, selected model, intent) | used by: engine/application/dtos/outbound, engine/domain/base_objects/llm, engine/domain/base_objects/model_set +8 more
│   │   │   │   ├── intent/   # what the user wants, in the model's words | used by: engine/domain/base_objects/llm, engine/domain/base_objects/step, session_runtime/application/runtime/llm +4 more
│   │   │   │   │   ├── value_objects/   # immutable values, no identity | used by: engine/domain/base_objects/llm
│   │   │   │   │   │   ├── confidence.py   [Confidence]   # schema: intent.confidence | used by: intent
│   │   │   │   │   │   ├── primary_intent.py   [PrimaryIntent]   # schema: intent.primary | used by: intent
│   │   │   │   │   │   └── secondary_intents.py   [SecondaryIntents]   # schema: intent.secondary | used by: intent
│   │   │   │   │   └── intent.py   [Intent]   # schema: intent | used by: engine/domain/base_objects/llm, engine/domain/base_objects/step, session_runtime/application/runtime/llm +4 more
│   │   │   │   └── value_objects/   # immutable values, no identity | used by: engine/application/dtos/outbound, engine/domain/base_objects/llm, engine/domain/base_objects/model_set +6 more
│   │   │   │       ├── call_details.py   [CallDetails]   # What went in and out of one LLM call, and what the user asked in the message it belongs to | used by: usage
│   │   │   │       ├── cost.py   [CostUsd]   # An amount in US dollars: a finite number, zero or more | used by: engine/domain/base_objects/llm, engine/domain/operations/metrics, session_runtime/application/runtime/metrics
│   │   │   │       ├── known_models.py   [OpenAIModels, GoogleModels, AnthropicModels, MistralModel...]   # The model ids the code knows, one enum per provider (the one file of the domain that holds several classes: test_shape) | used by: answer_checker_prompt, clarification_prompt, supported_model
│   │   │   │       ├── provider.py   [Provider]   # The providers whose models the code knows | used by: selected_model
│   │   │   │       ├── request_record.py   [RequestRecord]   # Immutable snapshot of a single LLM call: who asked, which step and model, the tokens, the cost | used by: engine/application/dtos/outbound, engine/domain/operations/metrics, session_runtime/domain/base_objects/session_objects
│   │   │   │       ├── selected_model.py   [SelectedModel, get_selected_model()]   # One selected LLM model: immutable, comparable by value, hashable and aware of its provider | used by: fallback_list, llm, request
│   │   │   │       ├── supported_model.py   [ModelIdList]   # The registry of supported providers and their model enums, by provider name | used by: selected_model
│   │   │   │       ├── token_count.py   [TokenCount]   # Accumulated token counts plus a request counter | used by: message_metrics, total_by
│   │   │   │       └── tokens_usage.py   [TokensUsage]   # The tokens a provider says a response used: what was sent, what came back and the total | used by: llm, response
│   │   │   ├── request/   # the request of one model call (messages, tools, sampling, reasoning, response format) | used by: engine/application/dtos/outbound, engine/domain/base_objects/mcp, session_runtime/application/runtime/flow +5 more
│   │   │   │   ├── max_tokens/   # cap on the tokens of an answer | used by: engine/domain/base_objects/llm, session_runtime/application/runtime/llm
│   │   │   │   │   └── max_tokens.py   [MaxTokens]   # The most tokens a model may write in an answer: a whole number of one or more (the old code also let a zero through, which no provider accepts) | used by: request, request_builder
│   │   │   │   ├── message/   # one message of the conversation sent to the model | used by: engine/application/dtos/outbound, engine/domain/base_objects/llm, session_runtime/application/runtime/flow +3 more
│   │   │   │   │   ├── value_objects/   # immutable values, no identity | used by: engine/application/dtos/outbound, engine/domain/base_objects/llm, session_runtime/domain/base_objects/session_objects +1 more
│   │   │   │   │   │   ├── content.py   [Content]   # The text of a message: not blank | used by: message
│   │   │   │   │   │   └── role.py   [Role]   # Who says a message: the system (the rules), the user, the assistant (the model) or a tool (an answer of a tool) | used by: engine/application/dtos/outbound, engine/domain/base_objects/llm, session_runtime/domain/base_objects/session_objects +1 more
│   │   │   │   │   └── message.py   [Message]   # One chat message: who says it and what | used by: engine/application/dtos/outbound, engine/domain/base_objects/llm, session_runtime/application/runtime/flow +2 more
│   │   │   │   ├── reasoning/   # how much a model may think | used by: engine/domain/base_objects/llm
│   │   │   │   │   ├── value_objects/   # immutable values, no identity | used by: engine/domain/base_objects/llm
│   │   │   │   │   │   └── reasoning_effort.py   [ReasoningEffort]   # How hard a model that can think is asked to think | used by: reasoning
│   │   │   │   │   └── reasoning.py   [ReasoningConfig]   # How much a model that can think is asked to think | used by: request
│   │   │   │   ├── response_format/   # the JSON schema the answer must follow | used by: engine/domain/base_objects/llm, session_runtime/application/runtime/llm, session_runtime/application/runtime/steps
│   │   │   │   │   ├── value_objects/   # immutable values, no identity | used by: engine/domain/base_objects/llm
│   │   │   │   │   │   ├── json_schema.py   [JsonSchema]   # The JSON schema a structured answer must follow: an object, kept as it was given | used by: response_format
│   │   │   │   │   │   └── schema_name.py   [SchemaName]   # The name the provider shows for the schema of a structured answer: not blank | used by: response_format
│   │   │   │   │   └── response_format.py   [ResponseFormat]   # A structured answer: the model must answer with a JSON object that follows this schema | used by: engine/domain/base_objects/llm, session_runtime/application/runtime/llm, session_runtime/application/runtime/steps
│   │   │   │   ├── temperature/   # sampling temperature | used by: engine/domain/base_objects/llm, session_runtime/application/runtime/llm
│   │   │   │   │   └── temperature.py   [Temperature]   # How random a model's answer is: a number from 0 to 1 (both included), as the code already limited it | used by: request, request_builder
│   │   │   │   ├── tool/   # a tool the model may call (name, description, parameters, read-only) | used by: engine/application/dtos/outbound, engine/domain/base_objects/llm, engine/domain/base_objects/mcp +1 more
│   │   │   │   │   ├── value_objects/   # immutable values, no identity | used by: engine/domain/base_objects/llm, session_runtime/domain/base_objects/session_objects
│   │   │   │   │   │   ├── read_only.py   [ReadOnly]   # True when the server says the tool changes nothing (the MCP `readOnlyHint`) | used by: tool
│   │   │   │   │   │   ├── tool_description.py   [ToolDescription]   # What a tool does, as shown to the model | used by: tool
│   │   │   │   │   │   ├── tool_name.py   [ToolName]   # The name of a tool, as its server knows it: not blank | used by: direct_call, tool
│   │   │   │   │   │   └── tool_parameters.py   [ToolParameters]   # The JSON schema of the arguments of a tool: an object (the server's own, kept as it came) | used by: tool
│   │   │   │   │   └── tool.py   [ToolDefinition]   # What the model is told about a tool: its name, what it does, the JSON schema of its arguments, and whether the server says it changes nothing | used by: engine/application/dtos/outbound, engine/domain/base_objects/llm, engine/domain/base_objects/mcp
│   │   │   │   ├── top_p/   # nucleus sampling value | used by: engine/domain/base_objects/llm
│   │   │   │   │   └── top_p.py   [TopP]   # The share of the likeliest words a model may choose from: a number from 0 to 1 (both included) | used by: request
│   │   │   │   └── request.py   [Request]   # What is sent to a model in one LLM call (it was `Payload`): the model, the messages, the sampling, the format of the answer, the tools | used by: llm
│   │   │   └── response/   # the generic response of a model call; more specific ones can sit beside it
│   │   │       └── generic_response.py   [GenericResponse]   # NEW: What ONE model call answered, whatever the step: text, raw JSON, token usage and metadata (model, provider, duration, finish reason). Later a more specific response can sit beside it | used by: LLMOutboundPort, Vercel adapter, ModelCallService, DefaultResponseMapper
│   │   ├── mcp/   # an MCP server declaration, the limits and budget of its tool calls, and what a call returned | used by: engine/application/assembly, engine/application/dtos/outbound, engine/application/services/tools +9 more
│   │   │   ├── entities/   # objects with identity or state that changes | used by: engine/application/services/tools
│   │   │   │   └── tool_failures.py   [ToolFailures]   # What one attempt of a step learned about its tool calls: did one end in a failure that asking again cannot fix, and which calls were made | used by: context_tool_activity
│   │   │   ├── helpers/   # functions that belong to no single object | used by: session_runtime/application/runtime/steps, session_runtime/application/runtime/tools
│   │   │   │   ├── action_outputs.py   [with_outputs()]   # `base` plus the results of the actions this one needs (and of its subactions, when it has any) | used by: named_functions
│   │   │   │   ├── contract_shape.py   [has_contract_shape()]   # Whether an answer already starts with the `key: value` lines of the tool contract, so no model has to clean it | used by: tool_result_cleaner
│   │   │   │   └── read_only_check.py   [read_only_refusal()]   # Why the fast path does not run a tool, or None when it may (ADR-019, T-08.4) | used by: direct_tool_call
│   │   │   ├── value_objects/   # immutable values, no identity | used by: engine/application/dtos/outbound, engine/application/services/tools, engine/domain/base_objects/flow +6 more
│   │   │   │   ├── job_settings.py   [JobSettings]   # How a server's job answers are followed (ADR-018): the protocol that finds the jobs in an answer, the tool that reads a job and the one that cancel... | used by: mcp
│   │   │   │   ├── server_name.py   [ServerName]   # The name of an MCP server: the key it has in its file of `mcps/`, and the name a profile and a plan use for it | used by: mcp
│   │   │   │   ├── tool_answer.py   [ToolAnswer]   # What a tool call gave back: its text and whether it is an error | used by: tools
│   │   │   │   ├── tool_call_record.py   [ToolCallRecord]   # One tool call, as the metrics and the usage report see it: the tool, how it ended, how long it took and how many tries | used by: engine/application/dtos/outbound, engine/domain/base_objects/mcp, session_runtime/domain/base_objects/session_objects
│   │   │   │   ├── tool_limit.py   [ToolLimit]   # Which tools ONE level allows (a profile, a flow, a step: PR-005 section 5, T-05.13): whole servers and/or single tools | used by: engine/domain/base_objects/flow, engine/domain/base_objects/mcp, engine/domain/base_objects/profile +3 more
│   │   │   │   ├── tool_outcome.py   [ToolOutcome]   # How a tool call ended | used by: tool_call_record, tools
│   │   │   │   ├── tool_scope.py   [ToolScope]   # The limits that apply to a step, one per level that is set | used by: tools
│   │   │   │   ├── tool_wait_budget.py   [ToolWaitBudget]   # How long the tool calls of one message may wait in total (the sum of their durations), and how much of it is spent | used by: wait_budget_holder
│   │   │   │   └── transport.py   [Transport]   # How an MCP server is reached: over the network by `sse` or `streamable_http` (they need a url), or as a program by `stdio` (it needs a command) | used by: mcp
│   │   │   └── mcp.py   [McpServer]   # An MCP server of `mcps/*.json`: how to reach it, which of its tools may be used, and how its jobs are followed (ADR-011, ADR-018) | used by: agent_assembler, assembly_result, tools
│   │   ├── model_set/   # an ordered list of models per step (first answers, the rest are fallbacks) and the price list | used by: engine/application/assembly/helpers, engine/application/services/files, engine/domain/base_objects/agent_configuration +11 more
│   │   │   ├── value_objects/   # immutable values, no identity | used by: engine/application/services/files, engine/domain/base_objects/flow, engine/domain/base_objects/model_set +10 more
│   │   │   │   ├── fallback_list.py   [FallbackList]   # The models a step may use, in order: the first answers, the next ones replace it when it is out of capacity (ADR-014) | used by: engine/domain/base_objects/model_set, engine/domain/base_objects/step, session_runtime/application/runtime/llm +3 more
│   │   │   │   ├── model_choice.py   [ModelChoice]   # What one level of a profile or a flow says about models (its `models`): an ordered list of model ids, or the name of a model set | used by: engine/domain/base_objects/flow, engine/domain/base_objects/profile, engine/domain/operations/assembly +1 more
│   │   │   │   ├── model_price.py   [ModelPrice]   # What a model costs, in US dollars per million tokens: one price for what is sent and one for what is written | used by: cost_of_call, price_list
│   │   │   │   ├── model_set_name.py   [ModelSetName]   # The name of a model set, as the file `model_sets/<name>.json` and a profile call it: not blank | used by: model_choice, model_set
│   │   │   │   └── price_list.py   [PriceList]   # The price of every model the service knows, by model id | used by: message_metrics, message_service, price_list_loader
│   │   │   └── model_set.py   [ModelSet]   # A named table of which models answer which step: `default` for the steps that say nothing, and one ordered list per step | used by: engine/application/assembly/helpers, engine/domain/base_objects/agent_configuration, engine/domain/operations/assembly +1 more
│   │   ├── profile/   # a profile DECLARATION: which flow, models, tools and settings a request gets; token hash and input needs | used by: engine/application/assembly/helpers, engine/application/services/files, engine/domain/base_objects/agent_configuration +7 more
│   │   │   ├── errors/   # errors this object raises | used by: engine/domain/base_objects/profile, session_runtime/application/runtime/session, session_runtime/domain/operations/inputs
│   │   │   │   ├── inputs_error.py   [InputsError]   # The `inputs` of a request are missing or invalid | used by: input_needs, inputs_reader, message_service
│   │   │   │   └── profile_mismatch.py   [ProfileMismatch]   # The run waiting for the user belongs to another flow than the one of the profile asked (the API answers PROFILE_MISMATCH) | used by: profile
│   │   │   ├── value_objects/   # immutable values, no identity | used by: engine/domain/base_objects/profile, session_runtime/application/runtime/flow, session_runtime/application/selector +2 more
│   │   │   │   ├── default_return.py   [DefaultReturn]   # What the answer of a profile carries when the request does not say `return`: only the text to say (`text`, the default), or the whole `Response` of... | used by: profile
│   │   │   │   ├── flow_override.py   [FlowOverride]   # What a profile changes about ONE flow (`flows.<flow>`): the models of the whole flow, the tools it may use, and the models of single steps of it (`... | used by: profile
│   │   │   │   ├── input_needs.py   [InputNeeds]   # The fields of the state a client may hand to a profile in `inputs` (what an earlier profile already found, when the client chains them) | used by: inputs_reader, profile, state_inputs
│   │   │   │   ├── profile_hash.py   [ProfileHash]   # The SHA-256 of what a profile is made of (its file without the token hash and the `tested` note, the flow it runs, the model set it names and the t... | used by: profile
│   │   │   │   ├── profile_name.py   [ProfileName]   # The public name of a profile, what a client sends in `profile` and the name of its file: lower-case letters, digits and `_`, starting with a letter... | used by: engine/domain/base_objects/profile, session_runtime/application/runtime/flow, session_runtime/application/selector +1 more
│   │   │   │   ├── profile_settings.py   [ProfileSettings]   # The numbers a profile may set for itself: how many turns of history it keeps and how many MCP calls one message may make (`0` is no limit) | used by: profile
│   │   │   │   ├── step_override.py   [StepOverride]   # What a profile changes about ONE step in every flow it runs (`overrides.<step>`): its models, the tools it may use, and its prompt | used by: profile
│   │   │   │   ├── tested_on.py   [TestedOn]   # The day of the last real run of a profile (`tested`, written as `YYYY-MM-DD` by `scripts/run_profile.py`) | used by: profile
│   │   │   │   └── token_hash.py   [TokenHash]   # The SHA-256 of the token a client must send to use a profile (`token_sha256` of the file) | used by: decide_access, profile
│   │   │   └── profile.py   [Profile]   # The DECLARATION of a profile (a `profiles/<name>.json`): what a client asks for | used by: engine/application/assembly/helpers, engine/application/services/files, engine/domain/base_objects/agent_configuration +5 more
│   │   ├── prompt/   # which prompt text and schema a step uses and how a profile changes them | used by: engine/application/services/files, engine/domain/base_objects/agent_configuration, engine/domain/base_objects/profile +5 more
│   │   │   ├── value_objects/   # immutable values, no identity | used by: engine/application/services/files, engine/domain/base_objects/agent_configuration, engine/domain/base_objects/profile +6 more
│   │   │   │   ├── prompt_override.py   [PromptOverride]   # What a profile may do to the prompt of one step: replace the step's prompt text, add text after it, or both | used by: engine/application/services/files, engine/domain/base_objects/agent_configuration, engine/domain/base_objects/profile +4 more
│   │   │   │   ├── prompt_ref.py   [PromptRef]   # Where a prompt text comes from: a file under prompts/ (`file`) or text written in the profile itself (`text`), never both | used by: engine/application/services/files, engine/domain/base_objects/profile, engine/domain/base_objects/prompt +1 more
│   │   │   │   └── schema_ref.py   [SchemaRef]   # A schema property a step uses: the file (relative to schema/response/) and the top-level key inside it | used by: answer_piece
│   │   │   └── prompt.py   [Prompt]   # The text of a step's prompt and, when it is known, where it came from (a file under prompts/ or text written in a profile) | used by: agent_configuration, prompt_reader
│   │   ├── settings/   # values read from settings that several parts use (history length, speech rate) | used by: engine/application/services/settings, session_runtime/domain/base_objects/session_objects
│   │   │   └── value_objects/   # immutable values, no identity | used by: engine/application/services/settings, session_runtime/domain/base_objects/session_objects
│   │   │       ├── history_limit.py   [HistoryLimit]   # How many REQUESTS a session remembers (not messages: a request with no reply is still one) | used by: agent_settings, history, session
│   │   │       └── speech_rate.py   [SpeechRate]   # How fast the robot talks, in characters per second: a finite number above zero | used by: agent_settings
│   │   └── step/   # a step DECLARATION: kind (LLM or code), what it reads and writes, its answer pieces | used by: engine/application/assembly/helpers, engine/application/services/files, engine/domain/base_objects/agent_configuration +7 more
│   │       ├── value_objects/   # immutable values, no identity | used by: engine/application/assembly/helpers, engine/domain/base_objects/flow, engine/domain/base_objects/profile +5 more
│   │       │   ├── answer_piece.py   [AnswerPiece]   # One part of the answer of an LLM step: the name it has in the answer and the property of `schema/response/` it is (a file and a key in it) | used by: answer_pieces
│   │       │   ├── answer_pieces.py   [AnswerPieces]   # What a step's answer is made of (`answer` of its declaration): pieces of `schema/response/` (and which of them are `required`), or one whole `schem... | used by: answer_schema, step
│   │       │   ├── format_name.py   [FormatName]   # The name of the format of a step's answer (`format_name`): the name the provider shows for the schema, and the one the scripted tests key on | used by: step
│   │       │   ├── function_name.py   [FunctionName]   # The NAME of a function the runtime provides: a code step's own function (`function`) or one of the slots of an LLM step (`functions`) | used by: step, step_functions
│   │       │   ├── state_field.py   [StateField]   # The NAME of a field of the state a flow carries (`message`, `actions`, `next_step`...): what a step reads and writes | used by: engine/domain/base_objects/profile, engine/domain/base_objects/step
│   │       │   ├── step_functions.py   [StepFunctions]   # The functions an LLM step names when a plain list of fields is not enough (`functions` of its declaration): `input` builds what the model is told,... | used by: step
│   │       │   ├── step_group.py   [StepGroup]   # The family a step belongs to (`group` of its declaration): the flow it was written for, or `common` for what two flows share | used by: step
│   │       │   ├── step_id.py   [StepId]   # The number of a step (`legacy_id` of its declaration, the old phase number): a label that stays next to the name in failures and metrics | used by: step
│   │       │   ├── step_kind.py   [StepKind]   # What runs a step: one call to a model (`llm`), one call to a model for each planned action (`llm_per_action`), or plain code with no model and no p... | used by: engine/application/assembly/helpers, engine/domain/base_objects/step, engine/domain/operations/assembly +1 more
│   │       │   ├── step_name.py   [StepName]   # The name of a step: the name of its `step_defs/<name>.json`, the one the flows, the profiles, the metrics and the model sets use | used by: engine/domain/base_objects/flow, engine/domain/base_objects/profile, engine/domain/base_objects/step
│   │       │   └── step_read.py   [StepRead]   # One field a step reads: the state field, the key the model is told it under, and whether it may be missing (no step before has to write it) | used by: plain_input, step
│   │       └── step.py   [Step]   # The DECLARATION of a step (a `step_defs/<name>.json`): what it is called, what runs it, what it reads from the state and writes back, and, for the... | used by: engine/application/assembly/helpers, engine/application/services/files, engine/domain/base_objects/agent_configuration +4 more
│   └── operations/   # pure rules that work over several objects | used by: engine/application/assembly, engine/application/dtos/outbound, engine/application/services/files +6 more
│       ├── assembly/   # checks over the whole configuration (names, references, data flow, schema versions) and the hash book | used by: engine/application/assembly, engine/application/services/files, engine/domain/base_objects/agent_configuration
│       │   ├── check_data_flow.py   [check_data_flow()]   # The problems of the data flow of the flow a profile runs: every step reads only what is there when it runs, and the step the result comes from writ... | used by: check_profile_references
│       │   ├── check_profile_references.py   [check_profile_references()]   # What a profile needs to work, checked against the flows, steps, model sets and tools it names | used by: agent_assembler
│       │   ├── check_step_names.py   [check_step_names()]   # The checks that an object cannot make alone because it must know the steps (the objects of a lower layer do not): - **flows**: each step a flow lis... | used by: agent_assembler
│       │   ├── check_tool_names.py   [check_tool_names()]   # The problems of the names in ONE `tools` limit (of a profile, a flow, a step or an override): an unknown server, an unknown tool, a bare tool name... | used by: check_profile_references, check_step_names
│       │   ├── dependent_problems.py   [DependentProblems]   # A file with a problem disables what uses it | used by: agent_assembler
│       │   ├── profile_hash_book.py   [ProfileHashBook]   # The hash of each profile, worked out ONCE at start: the SHA-256 of what the profile is made of (its file without the token hash and the `tested` no... | used by: agent_assembler, assembly_result
│       │   ├── raise_on_errors.py   [raise_on_errors()]   # Strict mode (the tests, `scripts/check_agent.py`): the first problem of the report stops everything
│       │   ├── runtime_steps.py   # The names of the two steps the runtime runs itself (answer_checker, user_clarification), which the assembly must not look for as declarations | used by: check_profile_references, check_step_names
│       │   └── schema_version_check.py   [SchemaVersionCheck]   # A file of the configuration says which version of its format it is written in (`schema_version`, a whole number), and only the supported ones are read | used by: config_loader
│       ├── failure/   # kinds of failure, how an exception is classified, retry rules and the apology | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/model, session_runtime/application/runtime/session +1 more
│       │   ├── classify_failure.py   [classify_failure()]   # The category of an error, from what it is and, for HTTP errors, its status code | used by: session_runtime/application/runtime/model, session_runtime/application/runtime/session, session_runtime/domain/operations/failure
│       │   └── failure_kind.py   [FailureKind]   # The categories of what can go wrong in a message | used by: engine/domain/operations/failure, session_runtime/application/runtime/flow, session_runtime/domain/operations/failure
│       └── metrics/   # cost of a call, cost of a message and totals | used by: engine/application/dtos/outbound, session_runtime/application/runtime/metrics
│           ├── cost_of_call.py   [billed_output_tokens(), cost_of_call()]   # The tokens billed as output: the answered ones plus the hidden thinking | used by: message_metrics, usage
│           ├── message_cost.py   [message_cost()]   # The cost in US dollars of the calls that have a price | used by: message_metrics
│           └── total_by.py   [total_by(), duration_by()]   # The tokens of the records grouped by any of RECORD_KEYS (`total_by(records, "profile", "model")`) | used by: message_metrics
└── infrastructure/   # the technology of the engine: adapters that receive a call (inbound) and adapters that make a call (outbound) | used by: composition_root
    ├── inbound/   # adapters that RECEIVE a call (HTTP request, direct call from the module above, file change)
    │   ├── config_watch/   # watches the files and asks the engine to reload
    │   │   └── config_watcher.py   [ConfigWatcher]   # NEW: Compares the fingerprint of the files and asks for a reload when it changes | used by: composition_root (started at start-up)
    │   └── session_runtime_link/   # what the runtime calls: one adapter per engine inbound port, plain code
    │       ├── configuration_adapter.py   [ConfigurationLinkAdapter]   # NEW: Receives the runtime's direct call, checks it and passes it to ConfigurationInboundPort | used by: runtime's EngineConfigurationAdapter
    │       ├── definitions_adapter.py   [DefinitionsLinkAdapter]   # NEW: Receives the runtime's direct call, checks it and passes it to DefinitionsInboundPort | used by: runtime's EngineDefinitionsAdapter
    │       ├── model_call_adapter.py   [ModelCallLinkAdapter]   # NEW: Receives the runtime's direct call, checks it and passes it to ModelCallInboundPort | used by: runtime's EngineModelCallAdapter
    │       ├── platform_adapter.py   [PlatformLinkAdapter]   # NEW: Receives the runtime's direct call, checks it and passes it to PlatformInboundPort | used by: runtime's EnginePlatformAdapter
    │       ├── tools_adapter.py   [ToolsLinkAdapter]   # NEW: Receives the runtime's direct call, checks it and passes it to ToolsInboundPort | used by: runtime's EngineToolsAdapter
    │       └── usage_adapter.py   [UsageLinkAdapter]   # NEW: Receives the runtime's direct call, checks it and passes it to UsageInboundPort | used by: runtime's EngineUsageAdapter
    └── outbound/   # adapters that MAKE a call (SDK, files, MCP, direct call to the module below) | used by: composition_root
        ├── clock/   # the system clock | used by: composition_root
        │   └── system_clock.py   [SystemClock]   # The clock of the machine, and a real wait | used by: outbound_adapters
        ├── config/   # environment settings, config files, resource files | used by: composition_root
        │   ├── definition_file_writer.py   [DefinitionFileWriter]   # NEW: Writes or deletes the file of a definition | used by: DefinitionsService (through ConfigSourcePort)
        │   ├── environment_settings.py   [EnvironmentSettings]   # The environment variables of the process, read each time (a setting may change while the service runs, as it does in the tests) | used by: outbound_adapters
        │   ├── file_config_source.py   [FileConfigSource]   # CHANGED (implements fingerprint() and the writes): Reads the configuration from the folders of the project: `profiles/`, `flows/`, `step_defs/`, `model_sets/` (one JSON file each, a file or a folder... | used by: outbound_adapters
        │   └── file_resources.py   [FileResources]   # The files of the project folder, by a path from its root written with `/` | used by: outbound_adapters
        ├── ids/   # uuid ids | used by: composition_root
        │   └── uuid_ids.py   [UuidIds]   # Random ids: the session id as a UUID text (as before), the others as 32 hex characters, and the 12-character id of an LLM call | used by: outbound_adapters
        ├── llm/   # calls the model providers | used by: composition_root
        │   ├── shared/   # provider config, schema cleaning and tool specs shared by every provider | used by: composition_root, engine/infrastructure/outbound/llm
        │   │   ├── providers/   # provider names, keys and models | used by: composition_root, engine/infrastructure/outbound/llm
        │   │   │   ├── availability.py   [any_provider_configured()]   # True when at least one provider is configured (a key, or Ollama's URL) | used by: adapter
        │   │   │   ├── config.py   [LLMConfig]   # Immutable configuration of the LLM adapter: the provider keys and the endpoints | used by: composition_root, engine/infrastructure/outbound/llm
        │   │   │   └── routes.py   [openai_compatible_credentials()]   # The (api key, base url) of the OpenAI-compatible route that serves the model, or None when no route does | used by: models
        │   │   ├── schemas/   # cleans and shapes the JSON schema of an answer for each provider | used by: engine/infrastructure/outbound/llm
        │   │   │   └── anthropic_schema.py   [anthropic_response_format(), sanitize_schema()]   # The `response_format` of an OpenAI-style call as Anthropic accepts it | used by: options
        │   │   └── tools/   # tool catalog and tool calls | used by: engine/infrastructure/outbound/llm
        │   │       ├── handlers.py   [handler_for()]   # The function that runs a tool when the model asks for it: through the tools port of the call (the scoped tools of the step, so a tool outside its s... | used by: resolver
        │   │       ├── resolver.py   [resolve_tool_specs()]   # The tools the model is told about (`Request.tools`, already limited by the scope of the step) as `ToolSpec`s whose handler runs through the tools p... | used by: tool_adapter
        │   │       └── spec.py   [ToolSpec]   # A tool as the model sees it, with no SDK type: a name, a description, a JSON Schema of the arguments and the function that runs it | used by: resolver, tool_adapter
        │   └── vercel/   # the only code that imports ai_sdk | used by: composition_root
        │       ├── adapter.py   [VercelAIAdapter]   # CHANGED (returns a GenericResponse (with metadata) through ProviderAnswerMapper): One stateless LLM call per `ask`: the request in, a domain `Response` out (read with `Response.from_model_json`, so an answer the domain refuses ra... | used by: outbound_adapters
        │       ├── messages.py   [build_messages()]   # The ai_sdk messages of a request: the system prompt (when there is one) and the user message | used by: adapter
        │       ├── models.py   [create_model(), resolve_provider_model()]   # The ai_sdk model for the request, with its sampling options (temperature, max tokens, top_p) | used by: adapter
        │       ├── options.py   [build_options()]   # The keyword arguments of `ai_sdk.generate_text` besides the model and the messages | used by: adapter
        │       └── tool_adapter.py   [resolve_tools()]   # The tools of a request as ai_sdk Tools | used by: options
        ├── mcp/   # the MCP client: connect, list tools, call, follow jobs | used by: composition_root
        │   ├── catalog/   # which servers are reachable and which tools they offer | used by: composition_root, engine/infrastructure/outbound/mcp
        │   │   ├── availability.py   [check_variable(), McpAvailabilityCheck]   # The optional availability check of an MCP server | used by: mcp_adapters
        │   │   └── tool_catalog.py   [ListingRecentlyFailed, MCPToolCatalog]   # The listing of this server failed less than FAILED_LISTING_TTL_SECONDS ago: it is not tried again yet | used by: availability, mcp_adapters, tool_executor
        │   ├── connection/   # client connections, limits and the call result | used by: composition_root, engine/infrastructure/outbound/mcp
        │   │   ├── call_result.py   [error_kind(), is_timeout(), error_types(), content_as_text()]   # What one MCP call came to: the answer dict, why it failed, how it ended | used by: tool_catalog, tool_executor
        │   │   ├── client_manager.py   [MCPClientManager]   # Opens a session to a configured MCP server: `sse` or `streamable_http` | used by: mcp_adapters, tool_catalog, tool_executor
        │   │   └── mcp_limits.py   [McpLimits]   # How long the MCP client waits | used by: tool_catalog, tool_executor
        │   ├── execution/   # runs a tool call and masks what must not be logged | used by: composition_root
        │   │   ├── masking.py   [masking_enabled(), mask_personal_columns()]   # Keeps the personal columns of a tool answer from reaching the model provider (T-01.9, finding e) | used by: tool_executor
        │   │   └── tool_executor.py   [MCPToolExecutor]   # What the application uses for MCP: `list_tools` to offer the tools of a server and `call_tool` to run one | used by: mcp_adapters
        │   ├── jobs/   # follows a tool call that became a job until its result | used by: engine/infrastructure/outbound/mcp
        │   │   ├── protocols/   # one follow-up protocol per MCP server family | used by: engine/infrastructure/outbound/mcp
        │   │   │   ├── common.py   [head_lines(), split_sections(), optional_int(), read_state()]   # What the Dynamics protocols share: how an answer is read | used by: dynamics_pending, dynamics_v1
        │   │   │   ├── dynamics_pending.py   [DynamicsPending]   # `dynamics_pending`: the shape `dynamics_microservice` answered on 2026-11-11 (T-07.5, ADR-018) | used by: registry
        │   │   │   └── dynamics_v1.py   [DynamicsV1]   # `dynamics_v1`: the jobs contract of `dynamics_microservice` since 2026-11-11 (T-07.5, ADR-018 | used by: registry
        │   │   ├── follow_up.py   [FollowUp]   # Follows the jobs of a tool answer to their result (ADR-018, T-07.4) | used by: tool_executor
        │   │   ├── protocol.py   [JobRef, JobProtocol, NoJobs]   # One job found in an answer: its id and, when the server gave one, the offset to read from | used by: engine/infrastructure/outbound/mcp
        │   │   └── registry.py   [known_protocols(), get_protocol()]   # The job protocols that exist, by name (ADR-018) | used by: reachable_servers, tool_executor
        │   ├── quiet_libraries.py   [quiet_client_libraries()]   # Keeps the chatty libraries under the MCP client (httpx, httpcore, mcp.client) at WARNING so no tool argument or answer is logged | used by: client_manager, mcp_adapters
        │   └── reachable_servers.py   [ReachableServers]   # Which of the servers of `mcps/` this client can use (T-10.12 hands it all of them, whatever their type or address): a supported transport, a URL wh... | used by: mcp_adapters
        ├── random/   # the system random generator | used by: composition_root
        │   └── system_random.py   [SystemRandom]   # Random numbers: seeded when a seed is given (the gestures repeat), free otherwise | used by: outbound_adapters
        └── usage/   # Langfuse reporter | used by: composition_root
            └── langfuse.py   [LangfuseUsageReporter]   # Sends every LLM call to Langfuse (langfuse.com) to see, per message: model, tokens (thinking included) and cost | used by: outbound_adapters
```

## 3. session_runtime

```
session_runtime/   # WHAT THE AGENT DOES FOR A SESSION: sessions, messages, the selector and the runner. Imports only the engine's door.
├── application/   # what the runtime does: the doors in and out, the selector and the runner that executes one message | used by: client_connection/infrastructure/inbound/http, composition_root, engine/application/assembly/helpers
│   ├── dtos/   # plain data that crosses a door | used by: client_connection/infrastructure/inbound/http, session_runtime/application/mappers/inbound, session_runtime/application/ports/inbound +4 more
│   │   ├── inbound/   # data that arrives through an inbound port | used by: client_connection/infrastructure/inbound/http, session_runtime/application/mappers/inbound, session_runtime/application/ports/inbound +4 more
│   │   │   ├── base/   # what every request and answer carries (ids, timestamp, success, error code) | used by: session_runtime/application/dtos/inbound
│   │   │   │   ├── base_request_dto.py   [BaseRequestDTO]   # What every request of the HTTP layer carries | used by: end_session_request_dto, message_received_request_dto, start_session_request_dto
│   │   │   │   └── base_response_dto.py   [BaseResponseDTO]   # What every answer of the service carries: whether it worked, a technical message, an error code and the correlation id | used by: end_session_response_dto, message_received_response_dto, start_session_response_dto
│   │   │   ├── configuration/   # the current configuration and its reload
│   │   │   │   ├── reload_request_dto.py   [ReloadRequestDTO]   # NEW: Ask for a reload, as client_connection sends it | used by: ConfigurationAdminPort, ReloadRequestMapper
│   │   │   │   └── reload_response_dto.py   [ReloadResponseDTO]   # NEW: What a reload did, as client_connection receives it | used by: ConfigurationAdminService, ReloadResponseMapper
│   │   │   ├── end_session/   # end a session | used by: client_connection/infrastructure/inbound/http, session_runtime/application/ports/inbound, session_runtime/application/runtime/session
│   │   │   │   ├── end_session_request_dto.py   [EndSessionRequestDTO]   # Request to end a session: its session id | used by: session_port, session_routes, session_service
│   │   │   │   └── end_session_response_dto.py   [EndSessionResponseDTO]   # Answer to ending a session: whether it ended | used by: session_port, session_service
│   │   │   ├── message/   # send a message to a session: its request and its answer | used by: client_connection/infrastructure/inbound/http, session_runtime/application/mappers/inbound, session_runtime/application/ports/inbound +4 more
│   │   │   │   ├── message_received_request_dto.py   [MessageReceivedRequestDTO]   # Request to send a message: session id, text, speak_movements, profile, token, inputs, return, pause_id, client | used by: client_connection/infrastructure/inbound/http, session_runtime/application/mappers/inbound, session_runtime/application/ports/inbound +3 more
│   │   │   │   └── message_received_response_dto.py   [MessageReceivedResponseDTO]   # Answer to a message: response, directives, awaiting_user_input, flow, profile, output, pause_id, discarded_pause | used by: session_runtime/application/mappers/inbound, session_runtime/application/ports/inbound, session_runtime/application/runtime/messages +1 more
│   │   │   └── start_session/   # start a session | used by: client_connection/infrastructure/inbound/http, session_runtime/application/ports/inbound, session_runtime/application/runtime/session
│   │   │       ├── start_session_request_dto.py   [StartSessionRequestDTO]   # Request to start a session: user and session name | used by: session_port, session_routes, session_service
│   │   │       └── start_session_response_dto.py   [StartSessionResponseDTO]   # Answer to starting a session: the new session id | used by: session_port, session_service
│   │   └── outbound/   # data this module sends through an outbound port
│   │       ├── configuration/   # the current configuration and its reload
│   │       │   └── configuration_snapshot_dto.py   [ConfigurationSnapshotDTO]   # NEW: The engine's snapshot as the runtime reads it | used by: ConfigurationPort, ConfigurationSnapshotMapper
│   │       ├── definitions/   # definitions of profiles, flows, steps, models, MCP servers, prompts, state fields and prices that can be added, edited or removed at runtime
│   │       │   ├── definition_response_dto.py   [DefinitionResponseDTO]   # NEW: The engine's answer to a change of definition | used by: DefinitionsPort, DefinitionChangeMapper
│   │       │   ├── remove_definition_request_dto.py   [RemoveDefinitionRequestDTO]   # NEW: Remove a definition, as the runtime sends it to the engine | used by: DefinitionsPort
│   │       │   └── upsert_definition_request_dto.py   [UpsertDefinitionRequestDTO]   # NEW: Add or replace a definition, as the runtime sends it to the engine | used by: DefinitionsPort
│   │       ├── model/   # model requests and answers
│   │       │   ├── model_answer_dto.py   [ModelAnswerDTO]   # NEW: The engine's answer to a model call | used by: ModelPort, DefaultResponseMapper
│   │       │   └── model_request_dto.py   [ModelRequestDTO]   # NEW: One model call as the runtime asks the engine | used by: ModelPort, ModelRequestMapper
│   │       ├── platform/   # clock, ids, random and settings values
│   │       │   └── platform_values_dto.py   [PlatformValuesDTO]   # NEW: Clock, ids, random and settings values as the runtime reads them | used by: clock/ids/random/settings ports, PlatformValuesMapper
│   │       ├── tools/   # tool catalog and tool calls
│   │       │   ├── tool_call_dto.py   [ToolCallDTO]   # NEW: One tool call as the runtime asks it | used by: ToolsPort, ToolCallMapper
│   │       │   ├── tool_catalog_dto.py   [ToolCatalogDTO]   # NEW: Servers and tools as the runtime reads them | used by: ToolsPort, ToolCatalogMapper
│   │       │   └── tool_result_dto.py   [ToolResultDTO]   # NEW: What a tool call returned, as the runtime reads it | used by: ToolsPort, ToolCallMapper
│   │       └── usage/   # usage records of model and tool calls
│   │           └── usage_record_dto.py   [UsageRecordDTO]   # NEW: One call to report, as the runtime sends it | used by: UsagePort, UsageRecordMapper
│   ├── mappers/   # turn raw data into dtos and dtos into domain objects, and the way back | used by: session_runtime/application/runtime/session
│   │   ├── inbound/   # raw data that arrives -> dto -> domain object, and the domain result -> dto | used by: session_runtime/application/runtime/session
│   │   │   ├── configuration/   # the current configuration and its reload
│   │   │   │   ├── reload_request_mapper.py   [ReloadRequestMapper]   # NEW: Turns the reload request DTO into the engine-side request | used by: ConfigurationAdminService
│   │   │   │   └── reload_response_mapper.py   [ReloadResponseMapper]   # NEW: Turns what the engine answered into the reload response DTO | used by: ConfigurationAdminService
│   │   │   ├── end_session/   # end a session
│   │   │   │   ├── end_session_request_mapper.py   [EndSessionRequestMapper]   # NEW: Turns the end session request DTO into the domain objects the service needs | used by: SessionService
│   │   │   │   └── end_session_response_mapper.py   [EndSessionResponseMapper]   # NEW: Turns the result of end session into its response DTO | used by: SessionService
│   │   │   ├── message/   # send a message to a session: its request and its answer | used by: session_runtime/application/runtime/session
│   │   │   │   ├── message_request_mapper.py   [MessageRequestMapper]   # NEW: Turns the message request DTO into domain objects (user message, inputs, pause id) | used by: MessageService
│   │   │   │   └── message_response_mapper.py   [message_response_of()]   # The answer of /session/message from the result of a run | used by: message_service
│   │   │   └── start_session/   # start a session
│   │   │       ├── start_session_request_mapper.py   [StartSessionRequestMapper]   # NEW: Turns the start session request DTO into the domain objects the service needs | used by: SessionService
│   │   │       └── start_session_response_mapper.py   [StartSessionResponseMapper]   # NEW: Turns the result of start session into its response DTO | used by: SessionService
│   │   └── outbound/   # domain object -> dto -> what the outside understands, and what comes back -> domain object
│   │       ├── configuration/   # the current configuration and its reload
│   │       │   └── configuration_snapshot_mapper.py   [ConfigurationSnapshotMapper]   # NEW: Turns the engine's snapshot DTO into what the selector reads | used by: EngineConfigurationAdapter, ConfigurationSelector
│   │       ├── definitions/   # definitions of profiles, flows, steps, models, MCP servers, prompts, state fields and prices that can be added, edited or removed at runtime
│   │       │   └── definition_change_mapper.py   [DefinitionChangeMapper]   # NEW: Maps a change of definition to the engine's DTO and the answer back | used by: EngineDefinitionsAdapter
│   │       ├── model/   # model requests and answers
│   │       │   ├── default_response_mapper.py   [DefaultResponseMapper]   # NEW: Turns a GenericResponse into the default Response (Response.from_model_json) | used by: StepCaller (as the parse function), EngineModelAdapter
│   │       │   └── model_request_mapper.py   [ModelRequestMapper]   # NEW: Turns a runtime Request into the engine's model call request | used by: EngineModelAdapter
│   │       ├── platform/   # clock, ids, random and settings values
│   │       │   └── platform_values_mapper.py   [PlatformValuesMapper]   # NEW: Turns the engine's platform DTO into plain values | used by: the clock, ids, random and settings adapters
│   │       ├── tools/   # tool catalog and tool calls
│   │       │   ├── tool_call_mapper.py   [ToolCallMapper]   # NEW: Maps a tool call to the engine's DTO and the result back | used by: EngineToolsAdapter
│   │       │   └── tool_catalog_mapper.py   [ToolCatalogMapper]   # NEW: Turns the engine's tool catalog DTO into ToolServers data | used by: EngineToolsAdapter
│   │       └── usage/   # usage records of model and tool calls
│   │           └── usage_record_mapper.py   [UsageRecordMapper]   # NEW: Turns a request record into the engine's usage DTO | used by: EngineUsageAdapter
│   ├── ports/   # doors: what the module offers (inbound) and what it needs from outside (outbound) | used by: client_connection/infrastructure/inbound/http, composition_root, session_runtime/application/runtime/session
│   │   ├── inbound/   # what OTHERS may ask of this module | used by: client_connection/infrastructure/inbound/http, composition_root, session_runtime/application/runtime/session
│   │   │   ├── configuration_admin_port.py   [ConfigurationAdminPort]   # NEW: Door: reload and add, edit or remove definitions, forwarded to the engine | used by: implemented by ConfigurationAdminService; called by ConfigurationAdminLinkAdapter
│   │   │   └── session_port.py   [SessionInboundPort]   # What the HTTP layer calls: the three operations of a session and whether the service can attempt a message | used by: client_connection/infrastructure/inbound/http, composition_root, session_runtime/application/runtime/session
│   │   └── outbound/   # what this module needs from outside, written as interfaces
│   │       ├── clock_port.py   [ClockPort]   # NEW: Now and waiting | used by: RetryWait, session services; implemented by EngineClockAdapter
│   │       ├── configuration_port.py   [ConfigurationPort]   # NEW: What the runtime asks the engine for the current snapshot | used by: ConfigurationSelector, ProfileGate; implemented by EngineConfigurationAdapter
│   │       ├── definitions_port.py   [DefinitionsPort]   # NEW: What the runtime asks to add, edit or remove a definition | used by: ConfigurationAdminService; implemented by EngineDefinitionsAdapter
│   │       ├── ids_port.py   [IdsPort]   # NEW: Ids of sessions and pauses | used by: SessionService, PauseMaker; implemented by EngineIdsAdapter
│   │       ├── model_port.py   [ModelPort]   # NEW: What the runtime asks to make ONE call to ONE model (retries and fallbacks are the runtime's, in runtime/model) | used by: ModelCaller, RetryingCaller, FallbackCaller; implemented by EngineModelAdapter
│   │       ├── random_port.py   [RandomPort]   # NEW: Randomness for gestures | used by: GestureBuilder; implemented by EngineRandomAdapter
│   │       ├── settings_port.py   [SettingsPort]   # NEW: Settings values | used by: AgentSettings; implemented by EngineSettingsAdapter
│   │       ├── tools_port.py   [ToolsPort]   # NEW: What the runtime asks about tools and to call one | used by: ToolServers, McpAction, ToolCaller; implemented by EngineToolsAdapter
│   │       └── usage_port.py   [UsagePort]   # NEW: What the runtime asks to report a call | used by: CallRecorder, MessageMetrics; implemented by EngineUsageAdapter
│   ├── runtime/   # runs ONE message: flow runner, steps, model calls, pauses, metrics, session services (was application/engine) | used by: composition_root, engine/application/assembly/helpers, session_runtime/application/selector
│   │   ├── configuration/   # forwards reload and definition changes to the engine
│   │   │   └── configuration_admin_service.py   [ConfigurationAdminService]   # NEW: Implements the admin door: forwards reload and definition changes to the engine and maps the answers | used by: ConfigurationAdminLinkAdapter
│   │   ├── flow/   # runs the steps of a flow in order, pauses to ask the user and resumes | used by: session_runtime/application/runtime/session, session_runtime/application/selector
│   │   │   ├── helpers/   # functions that belong to no single object | used by: session_runtime/application/runtime/session
│   │   │   │   └── resolve_waiting_question.py   [resolve_waiting_question()]   # What a message does to the question its session is waiting an answer to (`Session.resolve_pause` of the domain): the right `pause_id` and the same... | used by: message_service
│   │   │   ├── answer_checker.py   [AnswerChecker]   # The user replied to a question of the assistant | used by: flow_builder, resume_handler
│   │   │   ├── clarifier.py   [Clarifier]   # When a flow must pause, turns what the user must give (`FlowState.items_to_ask`) into one short, clear message for them | used by: flow_builder, pause_maker
│   │   │   ├── flow_runner.py   [FlowRunner]   # Runs one flow: the steps in order, stopping to ask the user when a step leaves the flow waiting, and resuming from the step that waited when the ne... | used by: flow_builder
│   │   │   ├── pause_maker.py   [PauseMaker]   # When a step leaves the flow waiting, makes the run that is kept for the next message: the state, the step that must run again, what was asked (info... | used by: flow_builder, flow_runner
│   │   │   ├── resume_handler.py   [ResumeHandler]   # The next message of the user while a run waits for an answer | used by: flow_builder, flow_runner
│   │   │   └── step_attempts.py   [StepAttempts]   # Runs a step again while its answer says `retry` or `error`, up to `AI_AGENT_MAX_ATTEMPTS` runs in all, when the place of the step in the flow asks... | used by: flow_builder, flow_runner
│   │   ├── llm/   # builds the request of a step and calls the model through the model port | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/steps, session_runtime/application/selector
│   │   │   ├── schemas/   # the JSON schema of a step's whole answer | used by: session_runtime/application/runtime/llm, session_runtime/application/runtime/steps, session_runtime/application/selector
│   │   │   │   └── answer_schema.py   [AnswerSchema]   # The JSON schema of the whole answer a step must give, built from the pieces of `schema/response/` its declaration names (or from the actions schema) | used by: answer_checker_prompt, flow_builder, step_caller
│   │   │   ├── call_recorder.py   [CallRecorder]   # After an answer, the record of the call in the metrics of the message: the step, the model that answered, the tokens, the cost, the duration and th... | used by: flow_builder, recording_model_caller
│   │   │   ├── recording_model_caller.py   [RecordingModelCaller]   # A call to a model that is written down: it asks the `ModelCaller` and, when a model answers, records the call in the metrics of the message (the st... | used by: clarifier, flow_builder, step_caller
│   │   │   ├── request_builder.py   [RequestBuilder]   # The ONE place a `Request` is built (D10): the steps and the clarification both come here, so the sampling and the system prompt scheme are the same... | used by: clarifier, flow_builder, step_caller
│   │   │   ├── step_caller.py   [StepCaller]   # CHANGED (asks the model caller, which asks ModelPort one call at a time): The call of ONE step: the models of the step in this flow, the request, the call | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/steps, session_runtime/application/selector
│   │   │   └── system_prompt_builder.py   [SystemPromptBuilder]   # The SYSTEM message of a step: the generic rules, what the robot can do, the current date and time, then the prompt of the step (replaced or added t... | used by: flow_builder, request_builder
│   │   ├── messages/   # the texts said to the user and the answers of a failure or refusal | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/session, session_runtime/application/runtime/steps
│   │   │   ├── helpers/   # functions that belong to no single object | used by: session_runtime/application/runtime/session
│   │   │   │   └── failure_answers.py   [failed_answer(), refused_answer()]   # The answer of /session/message when a message could not be processed or was refused | used by: message_service
│   │   │   └── messages.py   # The fixed sentences the user, a model or a client hears from the application | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/messages, session_runtime/application/runtime/session +1 more
│   │   ├── metrics/   # the records of ONE message (one per model call) and how they are reported | used by: composition_root, session_runtime/application/runtime/llm, session_runtime/application/runtime/profile +3 more
│   │   │   ├── helpers/   # functions that belong to no single object | used by: composition_root, session_runtime/application/runtime/llm
│   │   │   │   ├── log_llm_call.py   [log_llm_call()]   # The INFO line of every LLM call: which profile, flow, step and model, and how much | used by: application_services
│   │   │   │   └── reported_texts.py   [reported_input_text(), reported_output_text()]   # What was sent to the model, as the usage report shows it: the system prompt and the message, as chat messages, cut at 100,000 characters | used by: call_recorder
│   │   │   └── message_metrics.py   [MessageMetrics]   # The records of ONE message: one `RequestRecord` per LLM call (with the profile, flow, step, model, client, tokens, cost and the hash of the profile... | used by: session_runtime/application/runtime/llm, session_runtime/application/runtime/profile, session_runtime/application/runtime/session +2 more
│   │   ├── model/   # calls a model with retries and fallback models; the RUNTIME decides, the engine answers one call at a time | used by: session_runtime/application/runtime/llm, session_runtime/application/selector
│   │   │   ├── fallback_caller.py   [FallbackCaller]   # CHANGED (asks ModelPort with the next model of the list): The next models of the list of a step, once each and in order, ONLY after the chosen model was out of capacity (429, any 5xx, a timeout, no connection | used by: flow_builder, model_caller
│   │   │   ├── model_answer.py   [ModelAnswer]   # CHANGED (holds the parsed answer, the model that answered and the generic response): What a call to a model came to: the response, the model that really answered (the chosen one, or a fallback model) and when the call started and en... | used by: model_caller
│   │   │   ├── model_caller.py   [ModelCaller]   # CHANGED (now decides the retries and the fallback models and asks ModelPort one call at a time): The call of ONE step to a model with everything around it: the retries of the chosen model, then the fallback models after a lack of capacity, and... | used by: flow_builder, recording_model_caller
│   │   │   ├── retry_wait.py   [RetryWait]   # Waits before the next try of an LLM call | used by: flow_builder, retrying_caller
│   │   │   └── retrying_caller.py   [RetryingCaller]   # CHANGED (asks ModelPort and reads the answer with DefaultResponseMapper): Asks ONE model, again after a failure that can get better: up to `AI_AGENT_MAX_ATTEMPTS` tries in all, waiting a little after a lack of capacity | used by: flow_builder, model_caller
│   │   ├── profile/   # runs one message through one profile | used by: composition_root, session_runtime/application/runtime/session
│   │   │   └── profile_runner.py   [ProfileRunner]   # Runs one message through the flow of ONE profile | used by: application_services, message_service
│   │   ├── session/   # start and end a session, send a message, keep the sessions in memory | used by: composition_root
│   │   │   ├── message_service.py   [MessageService]   # One message of a session, from the request to the answer: the request must be valid, the session must exist, the profile must be allowed, the waiti... | used by: application_services, session_service
│   │   │   ├── session_registry.py   [SessionRegistry]   # The started sessions, in memory (lost when the service restarts) | used by: application_services, message_service, session_service
│   │   │   └── session_service.py   [SessionService]   # What the HTTP layer calls: start and end a session, send a message, and whether the service can attempt one | used by: application_services
│   │   ├── steps/   # what a flow runs: LLM steps, code steps and the two prompts the runtime runs itself | used by: engine/application/assembly/helpers, session_runtime/application/runtime/flow, session_runtime/application/selector
│   │   │   ├── code/   # steps that are plain code (action executor, tool caller, motion validator, gesture builder) | used by: engine/application/assembly/helpers, session_runtime/application/selector
│   │   │   │   ├── helpers/   # functions that belong to no single object | used by: engine/application/assembly/helpers, session_runtime/application/selector
│   │   │   │   │   └── code_steps.py   [code_step_names(), build_code_step()]   # The names a `kind: code` declaration may give as its `function` | used by: check_known_names, flow_builder
│   │   │   │   ├── action_asker.py   [ActionAsker]   # One call to a model for ONE action: it is told the action and what its step adds (`{"action": ..., **extra}`, written by `ModelInputText`) and it a... | used by: action_executor, operator_attempts, tool_result_cleaner
│   │   │   │   ├── action_executor.py   [inputs_needed_by(), is_action_ready(), settle_ready_actio...]   # Runs the planned actions in dependency order, one call each | used by: code_steps
│   │   │   │   ├── code_step_context.py   [CodeStepContext]   # Everything a code step may need to run, given by the flow builder: the caller of the models, the servers the step may use and the tools port it see... | used by: session_runtime/application/runtime/steps, session_runtime/application/selector
│   │   │   │   ├── gesture_builder.py   [GestureBuilder]   # Makes the arm gesture that goes with a spoken reply, from the emotion the reader found | used by: code_steps
│   │   │   │   ├── mcp_action.py   [McpAction]   # An action that calls a tool | used by: action_executor
│   │   │   │   ├── motion_validator.py   [MotionValidator]   # Checks that the movement sequence the planner wrote can be done | used by: code_steps
│   │   │   │   ├── operator_attempts.py   [OperatorAttempts]   # The MCP operator asked again while it gives nothing, up to `AI_AGENT_MAX_ATTEMPTS` times | used by: action_executor, mcp_action
│   │   │   │   ├── tool_caller.py   [ToolCaller]   # The fast flow (ADR-019, T-08.5): calls, in code, the tool the tool selector chose and keeps its answer as the output of the action | used by: code_steps
│   │   │   │   └── tool_result_cleaner.py   [ToolResultCleaner]   # The raw result of a tool is cleaned before other actions use it | used by: action_executor, mcp_action
│   │   │   ├── helpers/   # functions that belong to no single object | used by: engine/application/assembly/helpers, session_runtime/application/runtime/steps, session_runtime/application/selector
│   │   │   │   └── named_functions.py   [message_with_history(), planner_input(), safety_input(), ...]   # The user message with the earlier turns before it and the answers the user gave after it (the triage and the motion planner) | used by: action_executor, check_known_names, step_builder
│   │   │   └── runtime_prompts/   # the prompt the runtime runs itself when the user replies to a question | used by: session_runtime/application/runtime/flow, session_runtime/application/selector
│   │   │       └── answer_checker_prompt.py   [AnswerCheckerPrompt]   # The prompt the runtime runs itself when the user replied to a question of the assistant: was it the answer, a yes or a no, a reply that does not an... | used by: answer_checker, flow_builder
│   │   └── tools/   # tool calls decided by code, not by a model | used by: session_runtime/application/runtime/steps
│   │       └── direct_tool_call.py   [DirectToolCall]   # A tool call whose tool and arguments are already decided is made by code, not by a model that rewrites the answer (ADR-019, T-08.3) | used by: mcp_action, tool_caller
│   └── selector/   # turns a request into a Selection from the CURRENT snapshot: profile, flow, steps, models, tools | used by: composition_root, session_runtime/application/runtime/profile, session_runtime/application/runtime/session
│       ├── configuration_selector.py   [ConfigurationSelector]   # NEW: Once per message: takes the current snapshot, checks access, builds the flow and returns a Selection | used by: MessageService, ProfileRunner
│       ├── flow_builder.py   [FlowBuilder]   # CHANGED (builds from a snapshot, not from a fixed assembly): Builds, for ONE message, the runner of the flow a profile runs: the models of the profile for each step, the tools each step may use (every level t... | used by: application_services, profile_runner
│       ├── profile_gate.py   [ProfileGate]   # CHANGED (reads the profile from the current snapshot): Which profile a request may run: the one it names, or `default` when it names none (no token needed), if its token is right (`decide_access` of the... | used by: application_services, message_service
│       ├── state_inputs.py   [StateInputs]   # What a new run starts with besides the user's message: the fields the profile fills itself (`initial_state` of its file, Q13-7 A: it was checked an... | used by: application_services, profile_runner
│       ├── step_builder.py   [StepBuilder]   # A domain `Step` turned into what a flow runs | used by: flow_builder
│       └── tool_scopes.py   [ToolScopes]   # The tools a step of a flow may use for one profile (PR-005 section 5, T-05.13): those that EVERY level that is set allows | used by: flow_builder
├── domain/   # pure objects and rules of one session and its messages | used by: composition_root, engine/application/dtos/outbound, engine/domain/base_objects/flow +11 more
│   ├── base_objects/   # one folder per object; each has value_objects/, entities/, errors/ and helpers/ when it needs them | used by: engine/application/dtos/outbound, engine/domain/base_objects/flow, session_runtime/application/dtos/inbound +12 more
│   │   ├── default_response/   # the answer the steps that are in the project today give (a typed Response with one part per schema property) | used by: engine/application/dtos/outbound, session_runtime/application/runtime/steps, session_runtime/application/selector +3 more
│   │   │   ├── action/   # a step the model plans: its type, the tool it calls, what it needs | used by: session_runtime/application/runtime/steps, session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   ├── value_objects/   # immutable values, no identity | used by: session_runtime/application/runtime/steps, session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   │   ├── action_description.py   [ActionDescription]   # schema: action.description | used by: action
│   │   │   │   │   ├── action_error.py   [ActionError]   # schema: action.error | used by: action
│   │   │   │   │   ├── action_id.py   [ActionId]   # schema: action.id | used by: action
│   │   │   │   │   ├── action_output.py   [ActionOutput]   # schema: action.output | used by: action, action_results
│   │   │   │   │   ├── action_type.py   [ActionType]   # schema: action.action_type | used by: session_runtime/application/runtime/steps, session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   │   ├── dependencies.py   [Dependencies]   # schema: action.dependencies | used by: action
│   │   │   │   │   ├── mcp_context.py   [McpContext]   # schema: action.mcp_context | used by: action
│   │   │   │   │   ├── mcp_parameters.py   [McpParameters]   # schema: action.mcp_context.parameters | used by: action, mcp_context
│   │   │   │   │   ├── mcp_server_id.py   [McpServerId]   # schema: action.mcp_context.server_id | used by: mcp_context
│   │   │   │   │   ├── mcp_tool_name.py   [McpToolName]   # schema: action.mcp_context.tool_name | used by: mcp_context
│   │   │   │   │   └── required_inputs.py   [RequiredInputs]   # schema: action.required_inputs | used by: action
│   │   │   │   └── action.py   [Action]   # schema: $defs/action | used by: session_runtime/application/runtime/steps, session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   ├── constraints/   # limits the plan must respect | used by: session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   ├── value_objects/   # immutable values, no identity | used by: session_runtime/domain/base_objects/default_response
│   │   │   │   │   ├── language.py   [Language]   # schema: constraints.language | used by: constraints
│   │   │   │   │   ├── length.py   [Length]   # schema: constraints.length | used by: constraints
│   │   │   │   │   ├── output_format.py   [OutputFormat]   # schema: constraints.format | used by: constraints
│   │   │   │   │   └── tone.py   [Tone]   # schema: constraints.tone | used by: constraints
│   │   │   │   └── constraints.py   [Constraints]   # schema: constraints | used by: flow_state, response
│   │   │   ├── helpers/   # functions that belong to no single object | used by: session_runtime/domain/base_objects/session_objects
│   │   │   │   └── strip_markup.py   [strip_markup()]   # The text without stray tags, and without the blanks they leave | used by: flow_state
│   │   │   ├── mcp_routing/   # which MCP servers the plan uses | used by: session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   ├── value_objects/   # immutable values, no identity | used by: session_runtime/domain/base_objects/default_response
│   │   │   │   │   └── required_servers.py   [RequiredServers]   # schema: mcp_routing.required_servers | used by: mcp_routing
│   │   │   │   └── mcp_routing.py   [MCPRouting]   # schema: mcp_routing | used by: flow_state, response
│   │   │   ├── missing_information/   # what the plan still needs from the user | used by: session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   ├── value_objects/   # immutable values, no identity | used by: session_runtime/domain/base_objects/default_response
│   │   │   │   │   ├── blocking.py   [Blocking]   # schema: missing_information[].blocking | used by: missing_information
│   │   │   │   │   ├── missing_field.py   [MissingField]   # schema: missing_information[].field | used by: missing_information
│   │   │   │   │   └── why_needed.py   [WhyNeeded]   # schema: missing_information[].why_needed | used by: missing_information
│   │   │   │   └── missing_information.py   [MissingInformation]   # schema: missing_information[] | used by: flow_state, response
│   │   │   ├── next_step/   # what happens after the plan (ask, confirm, run, done) | used by: session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   ├── value_objects/   # immutable values, no identity | used by: session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   │   ├── blocking_reason.py   [BlockingReason]   # schema: next_step.blocking_reason | used by: next_step
│   │   │   │   │   ├── next_step_status.py   [NextStepStatus]   # schema: next_step.status | used by: flow_state, next_step
│   │   │   │   │   ├── ready_to_execute.py   [ReadyToExecute]   # schema: next_step.ready_to_execute | used by: next_step
│   │   │   │   │   ├── recommended_action.py   [RecommendedAction]   # schema: next_step.recommended_action | used by: next_step
│   │   │   │   │   ├── requested_user_input.py   [RequestedUserInput]   # schema: next_step.requested_user_input | used by: next_step
│   │   │   │   │   └── retry_action_id.py   [RetryActionId]   # schema: next_step.retry_action_id | used by: next_step
│   │   │   │   └── next_step.py   [NextStep]   # schema: next_step | used by: flow_state, response
│   │   │   ├── safety_and_validation/   # the safety verdict of the plan | used by: session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   ├── value_objects/   # immutable values, no identity | used by: session_runtime/domain/base_objects/default_response
│   │   │   │   │   ├── requires_confirmation.py   [RequiresConfirmation]   # schema: safety_and_validation.requires_confirmation | used by: safety_and_validation
│   │   │   │   │   └── sensitive.py   [Sensitive]   # schema: safety_and_validation.sensitive | used by: safety_and_validation
│   │   │   │   └── safety_and_validation.py   [SafetyAndValidation]   # schema: safety_and_validation | used by: flow_state, response
│   │   │   ├── task_category/   # the kind of task (conversation, movement, data...) | used by: session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   ├── value_objects/   # immutable values, no identity | used by: session_runtime/domain/base_objects/default_response
│   │   │   │   │   ├── task_complexity.py   [TaskComplexity]   # schema: task_category.complexity | used by: task_category
│   │   │   │   │   ├── task_domain.py   [TaskDomain]   # schema: task_category.domain | used by: task_category
│   │   │   │   │   └── task_type.py   [TaskType]   # schema: task_category.type | used by: task_category
│   │   │   │   └── task_category.py   [TaskCategory]   # schema: task_category | used by: flow_state, response
│   │   │   ├── user_goal/   # what the user wants done | used by: session_runtime/domain/base_objects/default_response, session_runtime/domain/base_objects/session_objects
│   │   │   │   ├── value_objects/   # immutable values, no identity | used by: session_runtime/domain/base_objects/default_response
│   │   │   │   │   ├── expected_outcome.py   [ExpectedOutcome]   # schema: user_goal.expected_outcome | used by: user_goal
│   │   │   │   │   └── summary.py   [Summary]   # schema: user_goal.summary | used by: user_goal
│   │   │   │   └── user_goal.py   [UserGoal]   # schema: user_goal | used by: flow_state, response
│   │   │   └── response.py   [Response]   # What one LLM call answered, one field per property of the schema (`schema/response/general/full.schema.json`) | used by: engine/application/dtos/outbound, session_runtime/application/selector, session_runtime/domain/base_objects/session_objects +2 more
│   │   └── session_objects/   # everything of the runtime that is not the default response | used by: engine/domain/base_objects/flow, session_runtime/application/dtos/inbound, session_runtime/application/mappers/inbound +10 more
│   │       ├── flow_run/   # the state of ONE run of a flow (FlowState and variants, results, a paused run, a built flow) | used by: engine/domain/base_objects/flow, session_runtime/application/mappers/inbound, session_runtime/application/runtime/flow +5 more
│   │       │   ├── entities/   # objects with identity or state that changes | used by: engine/domain/base_objects/flow, session_runtime/application/mappers/inbound, session_runtime/application/runtime/flow +5 more
│   │       │   │   ├── action_results.py   [ActionResults]   # What the actions of one run have settled so far: the output of each that worked and why each that did not work failed, by action id | used by: action_executor, tool_caller, tool_result_cleaner
│   │       │   │   ├── expression_flow_state.py   [ExpressionFlowState]   # The state of the expression flow: the exchange (`message` is what the user said, `reply` what the robot answers), the emotion found in it and the m... | used by: session_runtime/application/runtime/steps, session_runtime/application/selector, session_runtime/domain/base_objects/session_objects +1 more
│   │       │   │   ├── flow_result.py   [FlowResult]   # What a flow returns for a message: the reply for the user, the run that is still waiting for them (if any) and, for the movement and expression flo... | used by: session_runtime/application/mappers/inbound, session_runtime/application/runtime/flow, session_runtime/application/runtime/profile +1 more
│   │       │   │   ├── flow_state.py   [FlowState]   # What the steps of a flow read and write while ONE message travels through it, with the rules that belong to it alone: take the parts of a response,... | used by: engine/domain/base_objects/flow, session_runtime/application/runtime/flow, session_runtime/application/runtime/steps +3 more
│   │       │   │   ├── motion_flow_state.py   [MotionFlowState]   # The state of the movement flow: everything of the shared state (the triage of `identification` filled it), plus the movement sequence | used by: session_runtime/application/runtime/steps, session_runtime/application/selector, session_runtime/domain/base_objects/session_objects +1 more
│   │       │   │   └── paused_run.py   [PausedRun]   # CHANGED (gains snapshot_version): Everything needed to continue where a flow stopped to ask the user, without planning again: the state, the step that left the flow waiting, what wa... | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/profile, session_runtime/application/runtime/steps +1 more
│   │       │   ├── helpers/   # functions that belong to no single object | used by: session_runtime/domain/base_objects/session_objects
│   │       │   │   ├── new_state.py   [state_class_for(), new_state()]   # The class of the state of a flow that runs these steps: the one of the first step that needs its own, else the shared one | used by: built_flow
│   │       │   │   └── result_builders.py   [reply_of_the_state(), nothing_to_say(), movements_of_the_...]   # The final text the last writer left: conversation, special and fast | used by: built_flow
│   │       │   └── value_objects/   # immutable values, no identity | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/steps, session_runtime/application/selector
│   │       │       ├── answer_check.py   [Check]   # The verdict on a reply to a question the assistant asked: what it is, the answer it holds (for `answered`) and what to say when it is not one | used by: answer_checker
│   │       │       ├── built_flow.py   [BuiltFlow]   # A flow declaration with the steps it runs, ready: the `RunnableStep` of each place, in order | used by: flow_builder, flow_runner
│   │       │       ├── check_verdict.py   [CheckVerdict]   # What the next message of the user is, when a run is waiting for an answer: the answer, a yes, a no, something that is not an answer, or a request t... | used by: answer_check, answer_checker_prompt, resume_handler
│   │       │       └── runnable_step.py   [RunnableStep]   # One position of a flow, ready to run: what it is called, the function that does its work on the shared state, the condition after which the flow st... | used by: built_flow, step_attempts, step_builder
│   │       ├── movement/   # arm movements, emotions and gestures the robot can make | used by: session_runtime/application/dtos/inbound, session_runtime/application/runtime/steps, session_runtime/application/selector +4 more
│   │       │   ├── value_objects/   # immutable values, no identity | used by: session_runtime/application/runtime/steps, session_runtime/application/selector, session_runtime/domain/base_objects/session_objects +3 more
│   │       │   │   ├── arm.py   [Arm]   # The arms the robot has | used by: session_runtime/domain/base_objects/session_objects, session_runtime/domain/operations/gesture, session_runtime/domain/operations/movement
│   │       │   │   ├── direction.py   [Direction]   # The two ways an arm turns | used by: session_runtime/domain/base_objects/session_objects, session_runtime/domain/operations/gesture, session_runtime/domain/operations/movement
│   │       │   │   ├── emotion.py   [Emotion]   # The emotion a gesture expresses: the eight values of `schema/response/expression/emotion.schema.json` | used by: build_gesture, emotion_result, expression_flow_state
│   │       │   │   ├── gesture.py   [Gesture]   # The arm movements that go with a spoken reply, in order, each with the pause before it (`pause_seconds`) | used by: build_gesture
│   │       │   │   ├── intensity.py   [Intensity]   # How strong an emotion is: a whole number from 1 (barely there) to 5 (very strong), the enum of `schema/response/expression/intensity.schema.json` | used by: build_gesture, emotion_result, expression_flow_state
│   │       │   │   └── movement_limits.py   [MovementLimits]   # How much the robot may be asked to move in one go | used by: session_runtime/application/runtime/steps, session_runtime/application/selector, session_runtime/domain/operations/gesture +1 more
│   │       │   └── movement.py   [Movement]   # One arm movement of a sequence: which arm, how many degrees, and in which direction | used by: session_runtime/application/dtos/inbound, session_runtime/domain/base_objects/session_objects, session_runtime/domain/operations/flow +2 more
│   │       ├── profile_access/   # whether a request may run a profile (token, inputs) and why not | used by: session_runtime/application/selector
│   │       │   ├── helpers/   # functions that belong to no single object | used by: session_runtime/application/selector
│   │       │   │   └── decide_access.py   [decide_access()]   # May a request that asked for `name` with `token` run `profile`? `profile` is what the registry has under that name: None for an unknown or a disabl... | used by: profile_gate
│   │       │   └── value_objects/   # immutable values, no identity | used by: session_runtime/application/selector, session_runtime/domain/base_objects/session_objects
│   │       │       ├── access_decision.py   [AccessDecision]   # Whether a request may run the profile it asked for: allowed (no reason), or refused with the reason that goes to the log | used by: decide_access
│   │       │       └── access_reason.py   [AccessReason]   # Why a request was refused a profile | used by: access_decision, decide_access, profile_gate
│   │       ├── selection/   # what the selector chose for one message: profile, built flow, snapshot version
│   │       │   └── selection.py   [Selection]   # NEW: What the selector chose for one message: profile name, built flow, snapshot version | used by: ProfileRunner, PauseMaker
│   │       ├── session/   # a started session: its history, its pauses and its metrics | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/metrics, session_runtime/application/runtime/session
│   │       │   ├── entities/   # objects with identity or state that changes | used by: session_runtime/application/runtime/metrics, session_runtime/domain/base_objects/session_objects
│   │       │   │   ├── history.py   [History]   # What a session remembers: one HistoryEntry per request, oldest first | used by: session
│   │       │   │   └── session_metrics.py   [SessionMetrics]   # The records of the calls made while a session runs, in order: one RequestRecord per LLM call and one ToolCallRecord per MCP tool call | used by: message_metrics
│   │       │   ├── errors/   # errors this object raises
│   │       │   │   └── session_not_found.py   [SessionNotFound]   # No started session has that id (the service was restarted, or the id is wrong)
│   │       │   ├── value_objects/   # immutable values, no identity | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/session, session_runtime/domain/base_objects/session_objects
│   │       │   │   ├── history_entry.py   [HistoryEntry]   # What a session remembers of ONE request: the words of the user, the reply that was sent and, when the run had one, the structured Response | used by: history
│   │       │   │   ├── pause.py   [Pause]   # A question a session is waiting an answer to: the run that stopped, the id of the question and the profile that asked it | used by: message_service, session
│   │       │   │   ├── pause_id.py   [PauseId]   # The id of a question the service is waiting an answer to: the answer must carry it back, so a late or foreign answer is not taken for the right one | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/session, session_runtime/domain/base_objects/session_objects
│   │       │   │   ├── pause_refusal.py   [PauseRefusal]   # Why a message that carries a `pause_id` cannot answer the waiting question | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/session, session_runtime/domain/base_objects/session_objects
│   │       │   │   ├── pause_resolution.py   [PauseResolution]   # What a message does to the question that is waiting: it answers it (`run` is the run to resume), it throws it away (`discarded`), it is refused (`r... | used by: resolve_waiting_question, session
│   │       │   │   ├── session_id.py   [SessionId]   # The id of a started session, as the client holds it | used by: session
│   │       │   │   └── session_name.py   [SessionName]   # The name of the chat a session belongs to: it groups the messages of one chat in the cost tracker | used by: session
│   │       │   └── session.py   [Session]   # One started session: who it belongs to, the last requests it remembers and, when a run stopped to ask the user something, the question it waits for | used by: resolve_waiting_question, session_registry, session_service
│   │       ├── tool_call/   # a tool call whose tool and arguments are already decided | used by: session_runtime/application/runtime/steps, session_runtime/application/runtime/tools
│   │       │   └── value_objects/   # immutable values, no identity | used by: session_runtime/application/runtime/steps, session_runtime/application/runtime/tools
│   │       │       └── direct_call.py   [DirectCall]   # The call an action describes: the tool and its arguments, as the plan wrote them | used by: direct_tool_call, mcp_action, tool_caller
│   │       └── user/   # who is talking (name, email) | used by: session_runtime/domain/base_objects/session_objects
│   │           ├── value_objects/   # immutable values, no identity | used by: session_runtime/domain/base_objects/session_objects
│   │           │   ├── email.py   [Email]   # The email address of a user, when the client gave one | used by: user
│   │           │   └── username.py   [Username]   # The name a user starts a session with | used by: user
│   │           └── user.py   [User]   # Who is talking to the robot: a username and, when the client gave one, an email address | used by: session
│   └── operations/   # pure rules that work over several objects | used by: composition_root, session_runtime/application/runtime/flow, session_runtime/application/runtime/llm +4 more
│       ├── failure/   # kinds of failure, how an exception is classified, retry rules and the apology | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/model, session_runtime/application/runtime/session +1 more
│       │   ├── agent_failure.py   [AgentFailure, apology_for_unexpected()]   # A step could not be completed | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/model, session_runtime/application/runtime/session +1 more
│       │   ├── apology.py   [kind_of(), explanation_of(), apology()]   # The kind of a category given as a member or as text | used by: agent_failure, message_service
│       │   └── retry_rules.py   [worth_retrying(), capacity_problem(), daily_quota_used_up...]   # The provider is out of capacity or unreachable for now (429, any 5xx, a timeout, no connection): another model may answer | used by: fallback_caller, retry_wait, retrying_caller
│       ├── flow/   # rules that move data between a response and the flow state | used by: session_runtime/application/runtime/steps, session_runtime/application/selector
│       │   ├── emotion_result.py   [emotion_result()]   # The emotion reader's answer: the emotion and how strong it is (the default for one that is not valid: the reader must never stop a reply) and the f... | used by: named_functions
│       │   ├── load_from_response.py   [load_from_response()]   # The triage answer starts the state: every part it carries is taken | used by: named_functions
│       │   ├── motion_plan_result.py   [motion_plan_result()]   # The motion planner's answer: whether a movement was asked, the sequence as it wrote it (the validator refuses what cannot be done), its line to say... | used by: named_functions
│       │   ├── pause_conditions.py   [pause_condition_holds()]   # NEW: Whether a named pause condition holds for the state a step just wrote | used by: FlowRunner
│       │   ├── plain_apply.py   [PlainApply]   # What a step does with its answer when its declaration lists the fields it writes and names no `apply` function: each field is copied from the answe... | used by: step_builder
│       │   └── plain_input.py   [PlainInput]   # What a step is told when its declaration lists the fields it reads and names no `input` function: each field of the state, under the key the declar... | used by: step_builder
│       ├── gesture/   # builds the random arm gesture that goes with a reply | used by: session_runtime/application/runtime/steps
│       │   ├── build_gesture.py   [EmotionShape, _Way, build_gesture()]   # The shape of the randomness of one emotion (ranges, not recipes) | used by: gesture_builder
│       │   └── gesture_seconds.py   [movement_seconds(), gesture_seconds()]   # How long a movement takes the motor | used by: build_gesture
│       ├── inputs/   # reads the extra inputs a request carries | used by: composition_root, session_runtime/application/runtime/session
│       │   └── inputs_reader.py   [InputsReader]   # What a client sends in `inputs`: fields of the state (the `Response` of an earlier profile, or a field such as the `reply` a gesture is made for) | used by: application_services, message_service
│       ├── models/   # chooses the models of a step for a profile | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/llm, session_runtime/application/selector
│       │   ├── model_chooser.py   [ModelChooser]   # Which models answer a step of a flow for one profile, as an ordered list: the first answers, the next ones are tried when it is out of capacity (AD... | used by: clarifier, flow_builder, step_caller
│       │   └── resolve_models.py   [resolve_models()]   # The places a profile may name models for a step, from the most specific to the least | used by: model_chooser
│       ├── movement/   # refuses movements that cannot be done and says why | used by: session_runtime/application/runtime/steps
│       │   ├── refusal_texts.py   [too_many_movements(), too_far(), too_much_in_total()]   # The sentences the robot says when it refuses a movement (unknown arm, too far, too many, zero degrees...) | used by: refuse_movements
│       │   └── refuse_movements.py   [refusal_for()]   # Why the sequence cannot be done (a sentence to say), or None when every movement and the whole sequence are fine | used by: gesture_builder, motion_validator
│       └── prompting/   # builds the system prompt, the clarification prompt and the JSON a model is told | used by: session_runtime/application/runtime/flow, session_runtime/application/runtime/llm, session_runtime/application/runtime/steps +1 more
│           ├── build_system_prompt.py   [build_system_prompt()]   # The SYSTEM message of a step: the generic rules that apply to every step, what the robot can and cannot do, the current date and time, and then the... | used by: system_prompt_builder
│           ├── clarification_prompt.py   [ClarificationPrompt]   # The prompt the runtime runs itself when a flow must pause: it turns the missing inputs into a short message for the user | used by: clarifier
│           └── model_input_text.py   [ModelInputText]   # The text a step tells a model (Q13-4 A, ADR-021): a text is sent as it is | used by: session_runtime/application/runtime/steps, session_runtime/application/selector
└── infrastructure/   # the adapters of the runtime: the ones that receive the client's call and the ones that call the engine
    ├── inbound/   # adapters that RECEIVE a call (HTTP request, direct call from the module above, file change)
    │   └── client_link/   # what client_connection calls: the session and configuration doors of the runtime, plain code
    │       ├── configuration_admin_adapter.py   [ConfigurationAdminLinkAdapter]   # NEW: Receives client_connection's admin call and passes it to ConfigurationAdminPort | used by: client_connection's ConfigurationAdminAdapter
    │       └── session_adapter.py   [SessionLinkAdapter]   # NEW: Receives client_connection's direct call and passes it to SessionInboundPort | used by: client_connection's SessionRuntimeAdapter
    └── outbound/   # adapters that MAKE a call (SDK, files, MCP, direct call to the module below)
        └── engine_link/   # calls the engine's inbound adapters; implements the runtime's outbound ports
            ├── clock_adapter.py   [EngineClockAdapter]   # NEW: Implements the runtime's clock port by calling the engine's inbound adapter | used by: composition_root; used through ClockPort
            ├── configuration_adapter.py   [EngineConfigurationAdapter]   # NEW: Implements the runtime's configuration port by calling the engine's inbound adapter | used by: composition_root; used through ConfigurationPort
            ├── definitions_adapter.py   [EngineDefinitionsAdapter]   # NEW: Implements the runtime's definitions port by calling the engine's inbound adapter | used by: composition_root; used through DefinitionsPort
            ├── ids_adapter.py   [EngineIdsAdapter]   # NEW: Implements the runtime's ids port by calling the engine's inbound adapter | used by: composition_root; used through IdsPort
            ├── model_adapter.py   [EngineModelAdapter]   # NEW: Implements the runtime's model port by calling the engine's inbound adapter | used by: composition_root; used through ModelPort
            ├── random_adapter.py   [EngineRandomAdapter]   # NEW: Implements the runtime's random port by calling the engine's inbound adapter | used by: composition_root; used through RandomPort
            ├── settings_adapter.py   [EngineSettingsAdapter]   # NEW: Implements the runtime's settings port by calling the engine's inbound adapter | used by: composition_root; used through SettingsPort
            ├── tools_adapter.py   [EngineToolsAdapter]   # NEW: Implements the runtime's tools port by calling the engine's inbound adapter | used by: composition_root; used through ToolsPort
            └── usage_adapter.py   [EngineUsageAdapter]   # NEW: Implements the runtime's usage port by calling the engine's inbound adapter | used by: composition_root; used through UsagePort
```

## 4. client_connection

```
client_connection/   # WHAT THE CLIENT TOUCHES: HTTP routes, envelope, correlation id. Imports only the runtime's door.
├── application/   # what client_connection needs from the runtime (ports) and how raw HTTP is turned into dtos and back (mappers) | used by: client_connection/infrastructure/inbound/http
│   ├── mappers/   # turn raw data into dtos and dtos into domain objects, and the way back | used by: client_connection/infrastructure/inbound/http
│   │   ├── inbound/   # raw data that arrives -> dto -> domain object, and the domain result -> dto
│   │   │   ├── definitions_request_mapper.py   [DefinitionsRequestMapper]   # NEW: Raw admin body -> reload or definition DTO | used by: AdminRoutes
│   │   │   └── http_request_mapper.py   [HttpRequestMapper]   # NEW: Raw body and headers -> the runtime's inbound DTO, adding request id, timestamp and correlation id | used by: SessionRoutes
│   │   └── outbound/   # domain object -> dto -> what the outside understands, and what comes back -> domain object | used by: client_connection/infrastructure/inbound/http
│   │       ├── message_answer.py   [MessageAnswer]   # The `data` of the answer of /session/message: the reply, the movements to run (the ones asked for, or the gesture of the reply) and which flow answ... | used by: session_routes
│   │       └── session_answer_mapper.py   [SessionAnswerMapper]   # NEW: Start and end session results -> the `data` of the envelope | used by: SessionRoutes
│   └── ports/   # doors: what the module offers (inbound) and what it needs from outside (outbound)
│       └── outbound/   # what this module needs from outside, written as interfaces
│           ├── configuration_admin_port.py   [ConfigurationAdminPort]   # NEW: What client_connection needs: reload and change definitions | used by: AdminRoutes; implemented by ConfigurationAdminAdapter
│           └── session_runtime_port.py   [SessionRuntimePort]   # NEW: What client_connection needs: start, message, end, available | used by: SessionRoutes, HealthRoutes; implemented by SessionRuntimeAdapter
└── infrastructure/   # the adapters of client_connection: HTTP in, direct call to the runtime out | used by: composition_root
    ├── inbound/   # adapters that RECEIVE a call (HTTP request, direct call from the module above, file change) | used by: composition_root
    │   └── http/   # HTTP routes, envelope, correlation id, address | used by: composition_root
    │       ├── admin_routes.py   [AdminRoutes]   # NEW: (optional) POST routes to reload and to add, edit or remove a definition | used by: composition_root (http_container)
    │       ├── correlation_id.py   [CorrelationId]   # The id that follows a request across the services: the one the client sent, else the one of the trace the request belongs to (read from `shared_log... | used by: session_routes
    │       ├── envelope.py   [Envelope]   # The JSON shape of every answer is the project contract ``ApiEnvelope`` | used by: health_routes, session_routes
    │       ├── health_routes.py   [HealthRoutes]   # GET /health and GET /available | used by: inbound_adapters
    │       ├── http_address.py   [HttpAddress]   # The address the HTTP server listens on, read from HTTP_ADDR (the name and the format of dynamics_microservice) | used by: main
    │       └── session_routes.py   [SessionRoutes]   # POST /session/start, /session/message and /session/end | used by: inbound_adapters
    └── outbound/   # adapters that MAKE a call (SDK, files, MCP, direct call to the module below)
        └── session_runtime_link/   # calls the runtime's inbound adapters; implements client_connection's outbound ports
            ├── configuration_admin_adapter.py   [ConfigurationAdminAdapter]   # NEW: Implements ConfigurationAdminPort by calling the runtime's admin adapter | used by: composition_root; used through ConfigurationAdminPort
            └── session_runtime_adapter.py   [SessionRuntimeAdapter]   # NEW: Implements SessionRuntimePort by calling the runtime's client link adapter | used by: composition_root; used through SessionRuntimePort
```

## 5. composition_root

```
composition_root/
├── main.py                                  # the real main: app, run(), HTTP_ADDR, AI_AGENT_RELOAD
├── config/
│   ├── project_paths.py                     # was paths.py [ProjectPaths]: root, .env, resources_root
│   └── service_env_config.py                # (NEW, optional) HTTP_ADDR and AI_AGENT_RELOAD read in one place
├── startup/
│   ├── startup_errors.py                    # was startup_error.py [StartupError]
│   └── startup_report.py                    # [StartupReport]: log(), require_default()
├── containers/
│   ├── service_container.py                 # was create_app.py: create_app(), the order of today
│   ├── engine/
│   │   ├── platform_container.py            # settings, resources, config_source, clock, ids, random
│   │   ├── capabilities_container.py        # llm, usage_reporter, McpAdapters (was mcp_adapters.py)
│   │   ├── configuration_container.py       # AgentAssembler, ConfigurationCatalog, ConfigurationReloader, ConfigWatcher
│   │   └── session_runtime_link_container.py# the six inbound link adapters of the engine
│   ├── session_runtime/
│   │   ├── known_names_container.py         # KnownNames built from the runtime tables, passed to the assembly
│   │   ├── engine_link_container.py         # the nine outbound adapters that call the engine link
│   │   ├── services_container.py            # ConfigurationSelector, ProfileGate, ProfileRunner, SessionService
│   │   └── client_link_container.py         # the two inbound link adapters of the runtime
│   └── client_connection/
│       ├── session_runtime_link_container.py# the two outbound adapters that call the runtime link
│       └── http_container.py                # was inbound_adapters.py [InboundAdapters.attach]
└── dependencies/                            # plain functions, one module per thing built
    ├── engine/
    │   ├── settings_dependencies.py  resources_dependencies.py  config_source_dependencies.py
    │   ├── clock_dependencies.py  ids_dependencies.py  random_dependencies.py
    │   ├── llm_dependencies.py  usage_dependencies.py  mcp_dependencies.py
    │   ├── assembly_dependencies.py  catalog_dependencies.py  watcher_dependencies.py
    │   └── session_runtime_link_dependencies.py
    ├── session_runtime/
    │   ├── known_names_dependencies.py  selector_dependencies.py  engine_link_dependencies.py
    │   └── profile_dependencies.py  session_dependencies.py  client_link_dependencies.py
    └── client_connection/
        ├── session_runtime_link_dependencies.py
        └── routes_dependencies.py           # FastAPI app, SessionRoutes, HealthRoutes, AdminRoutes, TracingMiddleware
```

## 6. Root

```
ai-agent/
├── main.py                                  # entry point only: from composition_root.main import app, run
├── composition_root/                        # section 5
├── engine/                                  # section 2
├── session_runtime/                         # section 3
├── client_connection/                       # section 4
├── resources/                               # moved to the root
│   ├── profiles/  flows/  step_defs/  model_sets/  mcps/
│   └── prompts/  schema/  config/
├── tests/
│   ├── engine/{domain,application,infrastructure}/
│   ├── session_runtime/{domain,application,infrastructure}/    # application/golden/ goes here
│   ├── client_connection/{application,infrastructure}/
│   ├── composition_root/{config,startup,containers,dependencies}/
│   ├── architecture/                        # test_clean_architecture.py + the module and link rules
│   └── fixtures/  manual/  output/  readable_code/  scripts/
├── docs/architecture/                       # architecture.md, full-tree.md, engine.md, session-runtime.md, client-connection.md, composition-root.md
├── scripts/                                 # check_agent, check_docs, describe_class_usage, describe_layers, mock_llm, model_tables, run_profile, script_paths, split_schemas, tables/
├── deploy/                                  # Dockerfile, .dockerignore, k8s/
├── vendor/  windows/  .github/  requirements.txt  pytest.ini  README.md  CLAUDE.md  .env  .env.example
└── old/                                     # untouched until T-10.19
```
