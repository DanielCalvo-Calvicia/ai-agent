# The application layer (`application/`)

**Written again in epic T-10 (2026-11-18 to 2026-11-19), [ADR-021](../decisions/ADR-021-application-layer.md); the plan and its differences are [application-layout.md](../tasks/T-10_application-layer/application-layout.md) and the Notes of each task `T-10.1` to `T-10.19`.** The domain it uses is [domain.md](domain.md); how a message travels through all the layers is [architecture.md](architecture.md).

`application/` has three kinds of folder (epic T-11, 2026-11-23: the old nine layers were regrouped; nothing changed in how it runs, the golden file is the same):

- **the edges that did not change**: `dtos/`, `ports/` and `mappers/`;
- **`engine/`**: the internal code of the working agent, with no outside call of its own: the assembly of the configuration, the run of a profile and of a flow, the steps, the call to a model (the request, the schemas, the system prompt), the metrics of a message, the texts said to the user and the inspection of the servers;
- **`gateways/`**: every call to the outside through a port, kept apart from the engine: the model (retries and fallback models), the tools (scope, wait budget, direct call), the files (configuration, prompts, schemas, prices), the settings, the clock and the usage report;

It decides nothing about **how** the outside world is reached: that is a port, `gateways/` is the only place of `application/` that uses one to reach it, and `infrastructure/` implements it.

## Rules

1. **Dependencies go one way**, from `session_runtime/application/runtime/session` (the front door) down to the DTOs (the layers below); `gateways/*` never imports `engine/*`; the engine may name a port only as an abstract type handed to it (a constructor argument), and `composition_root -> infrastructure -> application -> domain` outside. `application/` imports `domain/` (`domain.base_objects.*`, `session_runtime.domain.operations.*`), the standard library, `shared_logging` and, in `dtos/inbound` only, `pydantic`. It never imports `infrastructure/`, `composition_root/` or `old/`; **`infrastructure/` never imports `domain/`**: an adapter gets the domain classes it needs from `application/dtos/outbound/*.py` (the domain's own classes re-exported, not copies) and the ports.
2. **Everything outside the process is a port** (`ports/outbound/`): files (`ResourcePort`), variables (`SettingsPort`), the clock and the wait (`ClockPort`), ids (`IdsPort`), randomness (`RandomPort`), the configuration files (`ConfigSourcePort`), the model (`LLMOutboundPort`), the MCP tools (`McpToolsPort`) and the usage report (`UsageReporterPort`). `application/` imports no `os`, `time`, `uuid`, `random`, `datetime` (but the DTO of the request) or `pathlib`, opens no file, reads no variable and does not sleep: `tests/architecture/application_guard/test_purity.py` keeps it so.
3. **No module singletons and no import-time side effects**; nothing registers itself when imported. A step is built from the domain `Step` declaration and two tables of names written in Python (`session_runtime/application/runtime/steps/helpers/named_functions.py`, `session_runtime/application/runtime/steps/code/helpers/code_steps.py`).
4. **The tools of a call are passed to the model port explicitly**: `LLMOutboundPort.ask(request, tools)`, where `tools` is the `ScopedTools` of the step (`McpToolsPort`): a tool outside the scope of the step is refused and no server is called. The signals of a tool call (a failure that asking again cannot fix, the time the message may still wait) go through `ToolActivityPort`, implemented by `session_runtime/application/runtime/tools/context_tool_activity.py` (two context variables).
5. **One class per file, final names, one `Request` builder** (`session_runtime/application/runtime/llm/request_builder.py`), the input and extra functions of the step declarations are in one file (`session_runtime/application/runtime/steps/helpers/named_functions.py`, since T-11.3) and the `apply` functions and the other pure rules are in `domain/operations/flow` (since T-11.2).
6. **No log line holds a tool argument, a tool answer, a token, an `inputs` value or the user's words**: a guard test (`tests/architecture/application_guard/test_logging.py`) checks every log call (a constant message and keyword names from an allow-list).
7. **Sync code**: FastAPI runs the message in a worker thread and the MCP adapter calls `anyio.run` inside it.

## The layers

`tests/architecture/application_guard/layout_rules.py` is the table the guard tests (`test_layers.py`, `test_shape.py`, `test_ports.py`, `test_purity.py`, `test_logging.py`, `test_dtos_outbound.py` and `tests/architecture/test_clean_architecture.py`) read. A unit (`session_runtime/application/runtime/steps`, `gateways/model`...) imports only the ones listed (the layer number is the table of `layout_rules.py`; units of the same layer never import each other):

| Layer | Unit | Imports | What it holds |
|---|---|---|---|
| L0 | `dtos/` | the domain | `inbound/` the request and answer objects of the three routes (pydantic); `outbound/` the domain's classes an adapter may use |
| L1 | `ports/` | `dtos` | `inbound/` (`SessionInboundPort`, `ToolActivityPort`) and `outbound/` (the nine ports above) |
| L2 | `mappers/`, `session_runtime/application/runtime/messages/` | `dtos` | the answer of `/message` from a run's result; the texts said to the user (refusals, pauses, tool failures) and the answer for a refusal or a failure |
| L2 | `gateways/settings/`, `clock/`, `files/`, `tools/`, `usage/` | `ports`, `dtos` | the settings read through `SettingsPort`; the date text and the wait; the configuration, prompts, schemas and prices read through the ports of files; the scope of a step, the tools it sees, the wait budget and the direct call of a tool; the usage report |
| L3 | `gateways/model/` | settings, `ports`, `dtos` | ONE call to a model: the retries, the fallback models, the wait; it records nothing |
| L3 | `session_runtime/application/runtime/metrics/` | `gateways/usage`, settings, `ports`, `dtos` | the records of one message, the log line, the texts that are reported |
| L4 | `session_runtime/application/runtime/llm/` | metrics, gateways | the call of ONE step: the request, the models chosen, the schemas, the system prompt, the record of the call (`RecordingModelCaller`) |
| L5 | `session_runtime/application/runtime/steps/` | L1 to L4 | what a flow runs for a step: the LLM step, the code steps, the inputs, applies and extras of the declarations, the two prompts the runtime runs itself |
| L6 | `session_runtime/application/runtime/flow/`, `engine/application/assembly/` | L1 to L5 | running one flow (steps, retries, pauses, resumes, and what a message does to a waiting question: `resolve_waiting_question`); building the whole agent from the files at start |
| L7 | `session_runtime/application/runtime/profile/` | L1 to L6 | running one message through ONE profile, and which profile a request may run (`ProfileGate`) |
| L8 | `session_runtime/application/runtime/session/` | everything below it that it needs | the front door: the started sessions in memory, starting and ending them, and one message from the request to the answer (`SessionService`, `MessageService`, `SessionRegistry`) |

## A message, from the front door down

`SessionService` (the inbound port) starts and ends sessions and hands each message to **`MessageService`**, made once: it refuses a request the domain refuses (`INVALID_REQUEST`, no model called), finds the session, lets `ProfileGate` choose the profile (the one named with its token, or `default`) and `resolve_waiting_question` decide what the message does to a question the session is waiting for, reads the `inputs` (`InputsReader`), builds the `MessageMetrics` of the message and calls **`ProfileRunner.run`**, which builds the runner of the profile's flow (`FlowBuilder`: the models of each step, the tools of its scope, the prompt with what the profile appends or replaces) and runs it (`FlowRunner`: steps in order, `StepAttempts` for `retry`, `PauseMaker` and `Clarifier` when a step leaves the flow waiting, `ResumeHandler` and `AnswerChecker` for the next message). Each LLM step is a call of **`StepCaller`** (`RecordingModelCaller` asks the gateway `ModelCaller`, which retries one model and goes to the next ones after a lack of capacity, and records the answer in the metrics with `CallRecorder`). The result goes back as a `FlowResult`, the session remembers the exchange, and `MessageResponseMapper` makes the answer.

## What the application does that the old one did not

- A failed step reports its **kind** as `error_code` (`AUTH`, `RATE_LIMIT`, `TIMEOUT`, `BAD_ANSWER`...); the old code gave `UNKNOWN` for every failure of a step.
- `INVALID_REQUEST`: a request field the domain refuses (a blank message, username or session id, a bad email) is refused with no model call.
- A model answer the domain refuses is retried on the same model and then fails as `BAD_ANSWER`; it never goes to the fallback models (Q13-1).
- The `settings` of a profile (`history_turns`, `max_mcp_calls_per_message`) and its `initial_state` are **applied** (the old code checked them and never used them); the number of a profile wins over the variable.
- The text the models are told is JSON written from `to_dict()` (`session_runtime/domain/operations/prompting/model_input_text.py`), not the Python `repr` of the objects (Q13-4 A).
- A tool the domain refuses (a blank name, parameters that are not an object) is skipped and counted, never shown; a blank action output is no result.
- The service does not start when `default` cannot run; any other profile with a problem is disabled and logged by file and count (`composition_root/startup/startup_report.py`).

## The tree

Since epic T-12 (2026-11-26) the trees are written one per module, by `python scripts/describe_layers.py --write` (`tests/scripts/test_describe_layers.py` fails when one drifts).

The tree of the files is in the document of each module (generated from the files by `scripts/describe_layers.py`): [engine.md](engine.md), [session-runtime.md](session-runtime.md) and [client-connection.md](client-connection.md).
