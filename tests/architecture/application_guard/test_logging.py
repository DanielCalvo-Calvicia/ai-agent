"""T-10.2: no log line holds a tool argument, a tool answer, a client's token, an `inputs` value or the user's words (constraint 5, docs/security/security.md)."""
import pytest

from tests.architecture.application_guard.layout_rules import ALLOWED_LOG_KEYS, FORBIDDEN_LOG_KEYS, logging_violations, real_tree
from tests.architecture.domain_guard.tree_builder import build_tree


def _found(source):
    return logging_violations(build_tree({"service/a.py": source}))


def test_the_real_application_logs_safely():
    assert logging_violations(real_tree()) == []


def test_the_two_lists_do_not_overlap():
    assert not ALLOWED_LOG_KEYS & FORBIDDEN_LOG_KEYS


# The last source is not a logger, so it is not checked.
@pytest.mark.parametrize(
    "source",
    [
        "logger.info('LLM call', profile=p, flow=f, step=s, model=m, total_tokens=3, cost_usd=0.1, duration_ms=5)\n",
        "logger.warning('Profile refused', profile=name, reason=reason)\n",
        "self.logger.error('Configuration problem', file=f, count=2)\n",
        "log.exception('Failed to process message', session_id=s)\n",
        "logger.debug('plain text')\n",
        "other.info(f'{x}')\n",
    ],
)
def test_a_safe_log_call_passes(source):
    assert _found(source) == []


@pytest.mark.parametrize(
    "key",
    sorted(FORBIDDEN_LOG_KEYS),
)
def test_a_forbidden_keyword_is_found(key):
    assert any(f"{key}=" in line and "user's words" in line for line in _found(f"logger.info('x', {key}=value)\n")), key


def test_a_keyword_outside_the_allow_list_is_found():
    assert any("not in the allow-list" in line for line in _found("logger.info('x', colour='red')\n"))


def test_a_computed_message_is_found():
    for call in (
        "logger.info(f'hello {name}')",
        "logger.info('a' + b)",
        "logger.info(message)",
        "logger.info()",
    ):
        assert any("constant text" in line for line in _found(call + "\n")), call


def test_formatting_arguments_are_found():
    assert any("one text and keywords" in line for line in _found("logger.info('a %s', value)\n"))


def test_a_double_star_is_found():
    assert any("**values" in line for line in _found("logger.info('x', **values)\n"))


def test_every_level_is_checked():
    for level in ("debug", "info", "warning", "error", "exception", "critical"):
        assert _found(f"logger.{level}('x', token=t)\n"), level
