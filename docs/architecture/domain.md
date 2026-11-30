# The domain layer (`domain/`)

**Built in epic T-09 (2026-11-16 to 2026-11-17), [ADR-020](../decisions/ADR-020-domain-base-objects.md).** The domain is written from scratch; the previous one is in `old/domain/` (read, never edited or imported). The service runs on it since epic T-10 ([application.md](application.md), [architecture.md](architecture.md)). This file describes what exists: **the domain modules of `engine/domain` and `session_runtime/domain`; their tests are under `tests/engine/domain/`, `tests/session_runtime/domain/` and the guards in `tests/architecture/domain_guard/`** (T-10.20 added `ToolAnswer`, `FlowState.items_to_ask` and `take_inputs`, `Movement.from_model_item`, `Request.for_step`).

The plan it was built from, with the decisions and the differences found on the way, is [domain-layout.md](../tasks/T-09_domain-base-objects/domain-layout.md) and the task files of the epic.

## Rules

- One file, one reason to change. Constants, errors, rules and data never share a file; one public class per file (the only exception is the catalog of known models).
- A base object is `domain/base_objects/<object>/`: its **root file is named after the folder** (`profile/profile.py`), plus `value_objects/` (always, even empty: it then holds only its `__init__.py`) and, when it has something for them, `entities/`, `helpers/` and `errors/`. **A function that is tied to one value object or entity is its method**, not a helper: `helpers/` holds only what is not attached to a single object (it works on plain data, on a collection, or needs several objects). The objects of `llm/` follow the same shape (`<object>/<object>.py` plus `value_objects/`).
- **The domain is data and pure rules.** `Flow`, `Step` and `Profile` are *declarations*: they hold names, lists and limits and run nothing. No file, variable, logging, clock or sleep in the domain; a rule that needs randomness takes the generator as an argument.
- An object may have `to_dict` and `from_dict` for its own fields; reading the JSON files stays outside.
- A rule that needs more than one object goes to `operations/`; a class that mixed responsibilities is split by responsibility.
- **The data folders are a contract** (`config/`, `flows/`, `profiles/`, `step_defs/`, `model_sets/`, `mcps/`, `schema/`): their format does not change, and the tests load every real file into its typed object and write it back exactly as it is.
- **The value objects check sensible values**, not only the schema (a primary intent is one of the schema's six, an email has the shape `name@domain`, a token count is not negative, a profile name is lower case...). The rules that are stricter than the old code are listed in each task file of T-09 and in [T-09.12](../tasks/T-09_domain-base-objects/T-09.12_verification.md).
- Personal data and the user's words live in `User`, `Username`, `Email`, `HistoryEntry`, `Session` and `Pause`: no log line, metric or span holds them ([security.md](../security/security.md)).

## Layers

Dependencies go one way. The table is read from `tests/architecture/domain_guard/layout_rules.py` when this file is made, and the test that checks it (`tests/architecture/domain_guard/test_layers.py`) fails on any import it does not allow.

```
L8  operations
L7  agent_configuration   session
L6  profile
L5  flow
L4  step
L3  model_set   mcp
L2  llm/request   llm/response            (they never import each other)
L1  llm/_shared   prompt   movement   user
L0  _shared
```

| Object | Layer | May import |
|---|---|---|
| `_shared` | L0 | nothing |
| `llm/_shared` | L1 | `_shared` |
| `movement` | L1 | `_shared` |
| `prompt` | L1 | `_shared` |
| `user` | L1 | `_shared` |
| `llm/request` | L2 | `_shared`, `llm/_shared` |
| `llm/response` | L2 | `_shared`, `llm/_shared` |
| `mcp` | L3 | `_shared`, `llm/_shared`, `llm/request`, `llm/response` |
| `model_set` | L3 | `_shared`, `llm/_shared` |
| `step` | L4 | `_shared`, `llm/_shared`, `prompt`, `mcp`, `model_set` |
| `flow` | L5 | `_shared`, `llm/_shared`, `movement`, `llm/request`, `llm/response`, `mcp`, `model_set`, `step` |
| `profile` | L6 | `_shared`, `prompt`, `mcp`, `model_set`, `step`, `flow` |
| `agent_configuration` | L7 | `_shared`, `prompt`, `model_set`, `step`, `flow`, `profile` |
| `session` | L7 | `_shared`, `llm/_shared`, `movement`, `user`, `llm/request`, `llm/response`, `mcp`, `flow`, `profile` |
| `operations/<purpose>` | L8 | any base object; no other `operations/` folder. Nothing imports `operations` |

## The base objects

### `_shared`

The bases every other object builds on: `ValueEnum` (`of()` gives the member or an `InvalidValue` that lists the valid values), `NonBlankText`, `Flag` (only a real bool), `TextList`, `Sha256Hex`; the errors (`DomainError`, `InvalidValue`, `ConfigError`); and the plain data of the configuration (`ConfigSnapshot`, `Loaded`).

### `llm/_shared`

What both sides of a model call use: `Intent`, `SelectedModel` and the catalog of known models (`known_models.py`, the one file with several classes), the provider ids, `TokenCount`, `CostUsd`, `RequestRecord`, `CallDetails`.

### `llm/request`

What is sent to a model: `Request`, `Message` and `Role`, `Temperature`, `TopP`, `MaxTokens`, `Reasoning`, the response format and the tools offered. One folder per concept, each `<object>/<object>.py` plus `value_objects/`.

### `llm/response`

What a model answers, with one value object per property of `schema/response/general/full.schema.json` (a test checks it): `Response`, `Intent` parts, `UserGoal`, `TaskCategory`, `Action`, `NextStep`, `MissingInformation`, `Constraints`, `SafetyAndValidation`, `McpRouting`; `Response.from_model_json` builds one from a model's JSON (`Response.from_sections` from the parts a client sent back); `helpers/strip_markup` cleans stray markup out of a text.

### `prompt`

A prompt as data: `Prompt`, `PromptRef` (a file under `prompts/` or inline text), `PromptOverride` (replace and append, per profile and step; `apply` gives the text of a step with it), `SchemaRef`.

### `movement`

The arms: `Movement`, `Arm`, `Direction`, `Emotion`, `Intensity`, `MovementLimits`, `SpeechRate` (`seconds_for` a reply), `Gesture`. A `Movement` does not check itself on purpose: the rule that refuses a bad one is `operations/movement`, and it must see the bad value to answer in words.

### `user`

Who talks to the robot: `User`, `Username`, `Email` (including its shape check). Personal data.

### `model_set`

Which models answer which step: `ModelSet` (a `default` and one ordered `FallbackList` per step), `ModelChoice` (a list or a set name, as a flow or profile writes it), `ModelPrice`, `PriceList`, `ModelSetName`.

### `mcp`

The tools: `McpServer` (all three transports and the job protocol as a name), `ToolLimit` and `ToolScope` (what a level allows and what a step may use), `ToolCallRecord`, `ToolWaitBudget`, `ToolFailures`, `DirectCall` and the helpers of the fast tool path.

### `step`

A `Step` is the declaration of one `step_defs/<name>.json`: kind (`llm`, `llm_per_action`, `code`), reads and writes, prompt, default models, intent, answer pieces. It runs nothing.

### `flow`

A `Flow` is the declaration of one `flows/<name>.json` (ordered `StepRef`s, hooks, `result_from`, tool limits, models). `FlowState` holds the working data of a message and the rules that belong to it alone, as methods (load or give back a `Response`, confirm, the pause and retry questions, the prompt text, the final reply); its two subclasses add a `cast`. Only what needs several objects is a function in `helpers/` (which state a flow starts with, the result of a flow). Also `PausedRun`, `FlowResult` and `Check` (the verdict on an answer to a question).

### `profile`

A `Profile` is the declaration of one `profiles/<name>.json`: a flow name or its own steps, models, tools, inputs, default return, step and flow changes. `Profile.compute_hash` is the old hash, byte for byte; `TokenHash.matches` checks a token in constant time; `InputNeeds` checks the inputs of a request; `helpers/decide_access` puts a name, a profile (or none) and a token together.

### `agent_configuration`

`AgentConfiguration` is the read-only registry of the configured service (profiles, flows, steps, model sets, step prompts) with an `AssemblyReport` of the problems found at start; `UnknownProfile` is its error.

### `session`

`Session` (user, `History`, `Pause`) and the rule that says what a message does to a waiting question, `Session.resolve_pause`; `SessionMetrics` holds the records of a run. No id is made here: the application makes them.

## `operations/`

Each folder is one purpose; a function there is pure, takes its settings as arguments and imports no other `operations/` folder.

- **`assembly/`**: The checks that need more than one object (flows and steps, profiles and everything they name, data flow, tool names). They return an `AssemblyReport` and raise nothing; `raise_on_errors` is the strict mode. Moved here from `application/` in T-11.2: `DependentProblems` (a file with a problem disables what uses it), `SchemaVersionCheck` (the supported `schema_version`s) and `ProfileHashBook` (the hash of each profile, worked out once).
- **`models/`**: `resolve_models`: flow step, then override, then flow, then profile, then the step's default; the whole list is replaced. `ModelChooser` (T-11.2) holds a profile and the model sets and answers which models and where the choice comes from.
- **`prompting/`**: `build_system_prompt`: generic rules, capabilities, date, then the step's text with the profile's override. T-11.2: `ModelInputText` (how what a step knows becomes the text a model reads) and `ClarificationPrompt` (the prompt of the question to the user).
- **`gesture/`**: `build_gesture`: random movements shaped by an emotion, about as long as the speech, every arm back where it started. The random generator is an argument.
- **`movement/`**: `refusal_for`: the limits applied to a sequence, a sentence to say or nothing.
- **`failure/`**: Classify an error, decide whether to retry, how long to wait, and the apology the user hears (a template, never the text of the error).
- **`metrics/`**: The cost of a call and the totals of a message by profile, flow, step, model or client.
- **`flow/`** (T-11.2): what a step does with a model's answer and with the state: `PlainApply` and `PlainInput` (the fields a declaration lists), `emotion_result`, `motion_plan_result` and `load_from_response` (a `Response` copied into a `FlowState`).
- **`inputs/`** (T-11.2): `InputsReader`, what a client may send in `inputs` (data, never instructions) read with the same checks as a model's answer.

Also moved in T-11.2: `ConfigObjects` (`agent_configuration/value_objects`), `RunnableStep` (`flow/value_objects`) and `ActionResults` (`flow/entities`).

## The tree

Since epic T-12 (2026-11-26) the trees are written one per module, by `python scripts/describe_layers.py --write` (`tests/scripts/test_describe_layers.py` fails when one drifts).

The tree of the files is in the document of each module (generated from the files by `scripts/describe_layers.py`): [engine.md](engine.md), [session-runtime.md](session-runtime.md) and [client-connection.md](client-connection.md).

## The guard tests

`python -m pytest tests/engine/domain tests/session_runtime/domain tests/architecture/domain_guard` runs everything. Four tests keep the layout true and run on the real `domain/`:

| Test | Fails when |
|---|---|
| `test_layers.py` | an object imports one it is not allowed to, or `operations` is imported by an object |
| `test_shape.py` | a folder lacks `__init__.py` or a required section, a root file is not named after its folder, a file has two public classes, a name is on the list of generic names |
| `test_schema.py` | `llm/response` and `llm/_shared/intent` do not have exactly one value object per property of `full.schema.json` |
| `test_purity.py` | the domain imports `os`, `time`, `logging`, `random` (except `build_gesture`), a network or process module, or calls `open`, `print`, `input`, `exec`, `eval` |

Each object has its own tests under `tests/engine/domain/` and `tests/session_runtime/domain/`; the data-folder contract tests are in them.

## Not here

The runtime that builds and runs the declarations (`FlowRunner`, `ProfileRunner`, `StepCaller`, `AnswerChecker`, the tool caller...), the readers of variables and files, the sleeps and retries of a call, the session registry and the id generators, the service, the ports, the DTOs, the mappers and the adapters are `application/`, `infrastructure/` and `composition_root/` (epic T-10): [application.md](application.md).
