# T-14 — `user_goal.agent_response`: the reply gets its own field

| | |
|---|---|
| Status | **done 2026-12-03 (planned 2026-12-02): T-14.1 to T-14.8 done; verified with scripted models and once on real models (`chat` and `special`, 16 messages, about $0.52), report in [T-14.8](T-14.8_verification.md); and one more real message traced on 2026-12-03: the triage left `agent_response` empty and `expected_outcome` stayed the triage's text; nothing is committed** |
| Kind | epic |
| Parent | project |
| Depends on | T-13 (committed as `31adb3e`; its verification T-13.15 is not needed) |
| Blocks | — |
| Branch | `feature_ui_web` for now; **nothing is committed until the maintainer asks** |

> Source: the maintainer's request of 2026-12-02 (the analysis in the conversation); decision in [T-14.1](T-14.1_decisions.md); the ADR is written by [T-14.7](T-14.7_documentation.md).

## Goal

Today `user_goal.expected_outcome` holds two different things: triage writes **the outcome the user wants** there, and the draft writer, the answer writer and the editor in chief then **overwrite it with the reply the robot says**. `FlowState.final_text()` reads the reply from it.

After this epic:

- `user_goal.expected_outcome` stays and means only **the successful outcome the user wants** (written by triage, never overwritten).
- A new field `user_goal.agent_response` holds **the text the agent says to the user** (written by the draft writer, the answer writer and the editor in chief; read by `final_text()`).

## Rules of the epic

- The `response` of `/message` is built from the same `FlowResult.reply`, and the request fields and the `error_code`s do not change. **One additive change of the public answer** (found in T-14.7; see the correction in [T-14.1](T-14.1_decisions.md)): the structured `output` of a `return: full` answer has `output.user_goal.agent_response`; a client that sends `inputs.user_goal` without it still works.
- **The golden file `tests/session_runtime/golden/flow_golden.json` changes on purpose, once** (T-14.5): the diff must show the new key in the schemas and the prompts and the reply moved to `agent_response`, and nothing else (no model, retry, order or tool call).
- `agent_response` is the user's reply: **no log line, metric or span holds it** (`tests/architecture/application_guard/test_logging.py`).
- **No real model is run without asking the maintainer first** (T-14.8 asks; `--mock` costs nothing). Never print, read out or copy `.env` values.
- The Python rules of `CLAUDE.md` apply to every task: readable explicit code (`tests/readable_code`, `call_layout --write` on new code), one class per file, the three usage comments written by `describe_class_usage.py`. A change to a prompt, a schema or a `domain/` object updates [docs/rules/schemas-and-prompts.md](../../rules/schemas-and-prompts.md) and the golden file.
- History (ADRs, proposals, notes of finished tasks) is not edited; documents that describe the present are.

## Order and size

Sizes: S = under half a day, M = about a day, L = more than a day. T-14.2 is the base; T-14.3 and T-14.4 can go in either order after it; the golden file waits for both.

| Order | Task | Name | Kind | State | Depends on | Size |
|---|---|---|---|---|---|---|
| 1 | [T-14.1](T-14.1_decisions.md) | Decisions | decision | done (2026-12-02) | — | S |
| 2 | [T-14.2](T-14.2_domain-and-schema.md) | Domain object, schema and the place the reply is read | code | done (2026-12-02) | T-14.1 | M |
| 3 | [T-14.3](T-14.3_scripts-and-tests.md) | `mock_llm.py` and the tests that build a goal | code | done (2026-12-02) | T-14.2 | M |
| 4 | [T-14.4](T-14.4_prompts.md) | The prompts | code | done (2026-12-02) | T-14.2 | M |
| 5 | [T-14.5](T-14.5_golden-file.md) | The golden file | test | done (2026-12-02) | T-14.3, T-14.4 | S |
| 6 | [T-14.6](T-14.6_web-ui-fixtures.md) | `web_ui/`: the recorded contract fixtures | code | done (2026-12-02) | T-14.5 | S |
| 7 | [T-14.7](T-14.7_documentation.md) | Documentation and ADR | docs | done (2026-12-02) | T-14.5, T-14.6 | M |
| 8 | [T-14.8](T-14.8_verification.md) | Verification | test | done (2026-12-03) | T-14.7 | M |

## Exit criteria

Every task is done; the Python suite and `npm run check` in `web_ui/` are green; the golden diff is exactly the one described; `final_text()` reads only `agent_response` and `expected_outcome` keeps the triage text to the end of a run; the documents of the table of `CLAUDE.md` are true; the report of T-14.8 says what was and was not checked.
