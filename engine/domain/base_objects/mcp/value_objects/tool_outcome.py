from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `ToolCallRecord`, `MCPToolExecutor`; the tests also use it.
# Path: engine/domain/base_objects/mcp/value_objects/tool_call_record.py, engine/infrastructure/outbound/mcp/execution/tool_executor.py
# Used for: How a tool call ended.
class ToolOutcome(ValueEnum):
    """How a tool call ended. A tool error is read from `error (<kind>): ...` (`input`, `not_found`, `retry_later`, `source_problem`, `internal`);
    `timeout` and `transport` are the call that did not finish or reach the server. The `job_*` ones are the end of an answer that held a job
    (ADR-018): read to its result, still running when the time was spent (with or without a cancel sent), or an answer the job protocol did not understand."""
    OK = "ok"
    TIMEOUT = "timeout"
    INPUT = "input"
    NOT_FOUND = "not_found"
    RETRY_LATER = "retry_later"
    SOURCE_PROBLEM = "source_problem"
    INTERNAL = "internal"
    TRANSPORT = "transport"
    JOB_DONE = "job_done"
    JOB_RUNNING = "job_running"
    JOB_CANCELLED = "job_cancelled"
    JOB_UNKNOWN_SHAPE = "job_unknown_shape"
