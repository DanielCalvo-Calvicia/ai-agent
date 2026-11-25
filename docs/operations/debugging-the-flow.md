# Debugging the flow, part by part

**Rewritten on 2026-11-19 (T-10.17).** The debug tools of the old layout (`debug_flow.py`, `debug_break.py` and `flow_trace.py`, which saved the request and the answer of every call to files) were not ported: they were built on the old runtime. What replaces them is smaller and is all in the repository today. The old ones are in `old/tests/` as a reference until T-10.19.

## 1. Read what a profile is made of

```powershell
& windows\Scripts\python.exe scripts\check_agent.py --explain special
```

The steps in order, the model of each (and where the choice comes from), the tools, the prompt changes, the hash and the cost of a full plan. No model is called. `scripts\check_agent.py` alone checks every file and prints each problem with its file.

## 2. Run a profile on the fixed messages

```powershell
& windows\Scripts\python.exe scripts\run_profile.py movement --mock        # a scripted model: no keys, no cost
& windows\Scripts\python.exe scripts\run_profile.py special --label before # REAL models: asks first, costs money
```

It saves `tests/output/profile_run_<profile>_<date>[_<label>].md`: each message, what a good answer must contain (boxes to tick), the answer, how the triage classified it, the calls, tokens, seconds and the seconds of each step. Run it before and after a change and compare. See `tests/manual/README.md`.

## 3. Follow one message in a test

The tests run the real application over a scripted model, so a message can be followed step by step with no keys:

- `tests/application/engine/profile/helpers.py`: `Harness(*script).run("special", "hello")` runs one profile; `harness.steps()` lists the steps that ran, `harness.llm.requests` holds every request the model got (system prompt, message, schema, tools) and `harness.last_metrics.request_log` the record of every call.
- `tests/application/golden/`: every call of 21 scenarios (the client's chain and each profile) with its model, system prompt, message, schema and sampling, in `flow_golden.json`.
- `tests/application/engine/session/helpers.py`: `Stack(*script)` is the whole service (sessions, gates, the message) over the same fakes.
- `tests/composition_root/helpers.py`: the real app with a fake for every outbound port; use it with FastAPI's `TestClient`.

The scripted model is `tests/application/fakes/scripted_llm.py` (one answer per call, in order) or `tests/application/golden/golden_llm.py` (an answer per response format).

## 4. Stop in a debugger

Run any of those tests under the debugger of the IDE, or `python -m pytest <test> -s --pdb`. Search for the names, not for line numbers (they move):

| Where | File and function |
|---|---|
| a message arrives | `session_runtime/application/runtime/session/message_service.py`, `MessageService.handle` |
| a profile starts its flow | `session_runtime/application/runtime/profile/profile_runner.py`, `ProfileRunner.run` |
| a step is about to run | `session_runtime/application/runtime/flow/flow_runner.py`, `FlowRunner` (the line that runs the step) |
| the request of a step is built | `session_runtime/application/runtime/llm/request_builder.py`, `RequestBuilder` |
| the answer just became a `Response` (every step) | `session_runtime/application/runtime/model/model_caller.py`, right after the call of the LLM port |
| the `Response` is built from the JSON | `session_runtime/domain/base_objects/default_response/response.py`, `Response.from_model_json` |
| the answer was loaded into the state | the `apply` of the step (`session_runtime/domain/operations/flow/plain_apply.py`, or the function its declaration names in `steps/applies/`) |
| an action got its result | `session_runtime/domain/base_objects/session_objects/flow_run/entities/action_results.py` and `action_executor.py` |
| a tool is called | `session_runtime/application/runtime/tools/scoped_tools.py` (the scope check) and `engine/infrastructure/outbound/mcp/execution/tool_executor.py` |
| a run pauses or resumes after a question | `session_runtime/application/runtime/flow/pause_maker.py` and `resume_handler.py` |
| a call fails and is retried or replaced | `session_runtime/application/runtime/model/retrying_caller.py` and `fallback_caller.py` |

The best place for "where the full response is allocated" is `ModelCaller` (the `Response` exists, the state does not have it yet) and the `apply` of each step (the state is completed).

## 5. Read the logs

Each LLM call is one INFO line (`LLM call`: profile, flow, step, model, client, tokens, cost, duration and the profile hash); no line holds a tool argument, a tool answer, a token or the user's words (see [monitoring](monitoring.md)). The trace of a request is its `x-trace-id` header.

A real process over HTTP with a scripted LLM, and Brain's chain: `contracts/tests/e2e/` (workspace root).
