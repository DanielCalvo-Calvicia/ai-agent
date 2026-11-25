"""T-10.4: the tool wait of one message is one number (the old code had two copies kept equal by a test)."""
from session_runtime.application.runtime.tools.tool_wait_limit import TOOL_WAIT_SECONDS


def test_the_tool_calls_of_a_message_may_wait_sixty_seconds_in_total():
    assert TOOL_WAIT_SECONDS == 60
