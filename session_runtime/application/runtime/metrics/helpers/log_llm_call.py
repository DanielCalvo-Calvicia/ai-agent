from shared_logging import get_logger

from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord

logger = get_logger(__name__)


# Used by: `new_session_service()`, `ProfileRuns`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/session_dependencies.py, scripts/run_profile.py
# Used for: The INFO line of every LLM call: which profile, flow, step and model, and how much.
def log_llm_call(record: RequestRecord) -> None:
    """The INFO line of every LLM call: which profile, flow, step and model, and how much. Never the text, a token of a client or a tool value
    (docs/security/security.md; `tests/application/test_logging.py` checks the keys). It was `CallLogLine.log`: it stores nothing, so it is a function; the metrics of a
    message are given the function to call, so a test can give another one."""
    cost_usd = None
    if record.cost_usd is not None:
        cost_usd = float(record.cost_usd)
    logger.info(
        "LLM call",
        profile=record.profile,
        flow=record.flow,
        step=record.phase_name,
        phase_id=record.phase_id,
        model=record.model,
        client=record.client,
        profile_hash=record.profile_hash[:12],
        prompt_tokens=record.prompt_tokens,
        completion_tokens=record.completion_tokens,
        total_tokens=record.total_tokens,
        cost_usd=cost_usd,
        duration_ms=record.duration_ms,
    )
